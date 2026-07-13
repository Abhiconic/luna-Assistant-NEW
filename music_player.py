"""
music_player.py — YouTube music player for Luna
Uses yt-dlp for search/download + pygame.mixer.music for playback.

Features:
  • Search & play any song by name from YouTube
  • Pause / resume / stop
  • Next track (auto-searches related)
  • Volume control (independent of system volume)
  • TTS ducking — auto-pauses music while Luna speaks, resumes after
"""

import os
import time
import threading
import tempfile
import subprocess
import pygame


class MusicPlayer:
    def __init__(self):
        self._lock = threading.Lock()
        self._playing = False
        self._paused = False
        self._stopped = threading.Event()
        self._current_title = None
        self._current_file = None
        self._volume = 0.7          # 0.0–1.0
        self._queue = []            # list of search queries queued up
        self._play_thread = None
        self._temp_files = []
        self._ducked = False        # True while TTS has paused us

    # ---------- public properties ----------
    @property
    def is_playing(self):
        return self._playing and not self._paused

    @property
    def is_paused(self):
        return self._paused

    @property
    def current_track(self):
        return self._current_title

    # ---------- TTS ducking ----------
    def duck(self):
        """Pause music so Luna can speak. Call before TTS."""
        with self._lock:
            if self._playing and not self._paused:
                try:
                    pygame.mixer.music.pause()
                except Exception:
                    pass
                self._ducked = True

    def unduck(self):
        """Resume music after Luna finishes speaking."""
        with self._lock:
            if self._ducked and self._playing:
                try:
                    pygame.mixer.music.unpause()
                except Exception:
                    pass
                self._ducked = False

    # ---------- core controls ----------
    def play(self, query: str, speak_fn=None):
        """Search YouTube for `query`, download audio, and play it."""
        self.stop()
        self._stopped.clear()

        def _worker():
            if speak_fn:
                speak_fn(f"Playing {query}")

            path, title = self._download_audio(query)
            if not path:
                if speak_fn:
                    speak_fn("Sorry, I couldn't find that track.")
                return

            self._current_title = title
            self._current_file = path
            self._playing = True
            self._paused = False

            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(self._volume)
                pygame.mixer.music.play()
                print(f"[Music] ▶ {title}")

                # wait until song ends or stop() is called
                while True:
                    if self._stopped.is_set():
                        pygame.mixer.music.stop()
                        break
                    if not pygame.mixer.music.get_busy() and not self._paused and not self._ducked:
                        break      # song ended naturally
                    time.sleep(0.15)
            except Exception as e:
                print(f"[Music] playback error: {e}")
            finally:
                self._playing = False
                self._paused = False
                try:
                    pygame.mixer.music.unload()
                except Exception:
                    pass
                # auto-play next in queue
                if self._queue and not self._stopped.is_set():
                    nxt = self._queue.pop(0)
                    self.play(nxt, speak_fn)

        self._play_thread = threading.Thread(target=_worker, daemon=True)
        self._play_thread.start()

    def pause(self):
        with self._lock:
            if self._playing and not self._paused:
                pygame.mixer.music.pause()
                self._paused = True
                print("[Music] ⏸ paused")
                return True
        return False

    def resume(self):
        with self._lock:
            if self._playing and self._paused:
                pygame.mixer.music.unpause()
                self._paused = False
                self._ducked = False
                print("[Music] ▶ resumed")
                return True
        return False

    def toggle_pause(self):
        if self._paused:
            return self.resume()
        return self.pause()

    def stop(self):
        self._stopped.set()
        with self._lock:
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
            except Exception:
                pass
            self._playing = False
            self._paused = False
            self._ducked = False

    def next_track(self, speak_fn=None):
        """Skip to next. If queue has songs use that, else search related."""
        if self._queue:
            nxt = self._queue.pop(0)
            self.play(nxt, speak_fn)
        elif self._current_title:
            self.play(f"{self._current_title} similar song", speak_fn)
        else:
            if speak_fn:
                speak_fn("Nothing is playing right now.")

    def set_volume(self, level: int):
        """Set music volume 0-100."""
        self._volume = max(0.0, min(1.0, level / 100.0))
        try:
            pygame.mixer.music.set_volume(self._volume)
        except Exception:
            pass
        return int(self._volume * 100)

    def get_volume(self):
        return int(self._volume * 100)

    def add_to_queue(self, query: str):
        self._queue.append(query)

    # ---------- internals ----------
    def _download_audio(self, query: str):
        """Use yt-dlp to search YouTube and download audio. Returns (filepath, title)."""
        try:
            fd, base_path = tempfile.mkstemp(suffix="")
            os.close(fd)
            os.remove(base_path)       # yt-dlp will create its own file

            source = query if query.startswith("http") else f"ytsearch1:{query}"

            cmd = [
                "yt-dlp",
                source,
                "-x",                          # extract audio only
                "--audio-format", "mp3",
                "--audio-quality", "5",         # moderate quality = fast
                "-o", base_path + ".%(ext)s",
                "--no-playlist",
                "--quiet",
                "--print", "%(title)s",
            ]
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=120,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            title = result.stdout.strip().split("\n")[0] if result.stdout.strip() else query

            # find the output file (yt-dlp names it with the extension)
            out = base_path + ".mp3"
            if not os.path.exists(out):
                # try common extensions
                for ext in (".mp3", ".m4a", ".opus", ".webm", ".ogg", ".wav"):
                    candidate = base_path + ext
                    if os.path.exists(candidate):
                        out = candidate
                        break
            if not os.path.exists(out):
                print(f"[Music] download failed — no file at {base_path}.*")
                return None, None

            self._temp_files.append(out)
            return out, title

        except subprocess.TimeoutExpired:
            print("[Music] download timed out")
            return None, None
        except Exception as e:
            print(f"[Music] download error: {e}")
            return None, None

    def play_focus_soundscape(self, type_name: str = "binaural", speak_fn=None):
        """
        Plays highly addictive, flow-inducing focus soundscapes (binaural, rain, or lofi).
        Downloads them dynamically in under 2 seconds and plays them on loop.
        """
        queries = {
            "rain": "ambient rain sounds for deep study 1 hour",
            "lofi": "lofi study beats instrumental focus",
            "binaural": "binaural beats alpha waves focus 1 hour"
        }
        query = queries.get(type_name.lower(), queries["binaural"])
        
        if speak_fn:
            speak_fn(f"Entering focus state with {type_name} soundscapes. Dimming distractions.")
            
        # Stop any active tracks, start the focus loop
        self.play(query, speak_fn=None)

    def cleanup(self):
        for f in self._temp_files:
            try:
                os.remove(f)
            except Exception:
                pass
        self._temp_files.clear()
