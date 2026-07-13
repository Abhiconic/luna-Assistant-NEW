"""
Luna — Fast, Natural AI Voice Assistant
----------------------------------------
Features:
  • Offline wake-word detection (Vosk) — instant, no API calls
  • Streaming Gemini responses (speaks as it generates)
  • Streaming edge-tts with natural neural voice + pygame channel playback
  • Smart home control (Tuya / Smart Life) — lights, fans, plugs
  • Fast parallel website opening
  • Music, news, weather, system (shutdown/restart/lock)
  • "Stop" voice-interrupt during speech (barge-in)

Requires:
  pip install google-genai edge-tts pygame SpeechRecognition pyaudio \
              requests pywhatkit vosk sounddevice numpy tinytuya python-dotenv
  Download Vosk small model and extract to ./vosk-model/
"""

import os
import sys

# Prevent OpenMP / Intel MKL library collision crashes in Windows subprocess environments
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

# ── Load DLL paths for PyInstaller frozen environment ──
if getattr(sys, 'frozen', False):
    base = sys._MEIPASS
    dll_paths = [
        base,
        os.path.join(base, '_internal'),
        os.path.join(base, '_internal', 'torch', 'lib'),
        os.path.join(base, '_internal', 'torch', 'bin'),
        os.path.join(base, '_internal', 'torch'),
        os.path.join(base, '_internal', 'vosk'),
    ]
    # Add Nvidia CUDA DLLs if present
    nvidia_root = os.path.join(base, '_internal', 'nvidia')
    if os.path.isdir(nvidia_root):
        for root, dirs, files in os.walk(nvidia_root):
            if any(f.endswith('.dll') for f in files):
                dll_paths.append(root)
            
    for p in dll_paths:
        if os.path.isdir(p):
            try:
                os.add_dll_directory(p)
            except (OSError, AttributeError):
                pass
            os.environ['PATH'] = p + os.pathsep + os.environ.get('PATH', '')

# ── Early PyTorch Import to prevent WinError 1114 DLL conflicts ──
HAS_TORCH = False
try:
    import torch
    HAS_TORCH = True
except Exception as e:
    print("[VAD Warning] Failed to import PyTorch early:", e)

import re
import random
import json
import time
import queue
import asyncio
import threading
import tempfile
import webbrowser
import ctypes
import concurrent.futures
from urllib.parse import quote_plus
from app_launcher import open_app, close_app
import requests
import numpy as np
import sounddevice as sd
import speech_recognition as sr
import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="pygame")
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "hide"
import pygame
import edge_tts
try:
    import pywhatkit as kit
except Exception as e:
    print("[Warning] pywhatkit import failed (offline mode):", e)
    kit = None
from vosk import Model, KaldiRecognizer, SetLogLevel
from system_control import handle_system_command
from groq import Groq
from web_search import search_for_prompt
import sys

def get_bundled_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller/Electron bundle."""
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
        path = os.path.join(base_dir, relative_path)
        if os.path.exists(path):
            return path
        path = os.path.join(sys._MEIPASS, relative_path)
        if os.path.exists(path):
            return path
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, relative_path)

if sys.platform == "win32":
    appdata = os.getenv('APPDATA')
    if appdata:
        LUNA_USER_DIR = os.path.join(appdata, "luna-desktop")
    else:
        LUNA_USER_DIR = os.path.expanduser("~/.luna-desktop")
else:
    LUNA_USER_DIR = os.path.expanduser("~/.luna-desktop")

os.makedirs(LUNA_USER_DIR, exist_ok=True)

VOICE_CONFIG_PATH = os.path.join(LUNA_USER_DIR, "voice_config.txt")
STT_CONFIG_PATH = os.path.join(LUNA_USER_DIR, "stt_config.txt")
CACHE_DIR = os.path.join(LUNA_USER_DIR, "audio_cache")
os.makedirs(CACHE_DIR, exist_ok=True)

_original_print = print

def safe_print(*args, **kwargs):
    """Safely print arguments to console, replacing characters that the active codepage cannot display."""
    try:
        _original_print(*args, **kwargs)
    except UnicodeEncodeError:
        try:
            enc = sys.stdout.encoding or 'utf-8'
            safe_args = []
            for arg in args:
                if isinstance(arg, str):
                    safe_args.append(arg.encode('utf-8', errors='replace').decode(enc, errors='replace'))
                else:
                    safe_args.append(arg)
            _original_print(*safe_args, **kwargs)
        except Exception:
            pass

print = safe_print

# ------------------ OPTIONAL: smart home ------------------
try:
    import tinytuya
    TUYA_AVAILABLE = True
except ImportError:
    TUYA_AVAILABLE = False

# ------------------ CONFIG ------------------
from dotenv import load_dotenv
load_dotenv()
user_env_path = os.path.join(LUNA_USER_DIR, ".env")
if os.path.exists(user_env_path):
    load_dotenv(user_env_path, override=True)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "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")  # Get free key: https://console.groq.com/keys
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
GROQ_MODEL  = "llama-3.3-70b-versatile"  # Fast & smart, free tier
GROQ_VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"
NEWS_API_KEY   = "a4e6b8d0192f4bf3a9a5eb6b1aed52bb"
WEATHER_API_KEY = "c8f2b009e97658066c06488cd2018920"   # optional — get free key at openweathermap.org
DEFAULT_CITY    = "Umaria"

VOSK_MODEL_PATH = get_bundled_path("vosk-model")          # folder where you extracted the model
SAMPLE_RATE     = 16000

# ── Local Whisper STT (faster-whisper) ──────────────────────────────
# Runs entirely on YOUR PC — free, no API key, no billing, offline.
# Model downloads automatically on first use (~1.5 GB for 'medium').
# Options: 'tiny' (fast), 'base', 'small', 'medium' (recommended), 'large-v3' (most accurate but slow on CPU)
WHISPER_MODEL_SIZE = "small"
_whisper_model = None  # lazy-loaded on first transcription call

_luna_stt_engine = None
_stt_engine_lock = threading.Lock()

def _get_luna_stt_engine():
    """Lazy-load the optimized LunaSTTEngine (thread-safe)."""
    global _luna_stt_engine
    with _stt_engine_lock:
        if _luna_stt_engine is None:
            import luna_stt
            _luna_stt_engine = luna_stt.LunaSTTEngine(model_size=WHISPER_MODEL_SIZE)
        return _luna_stt_engine

WAKE_WORDS      = [
    "luna", "hey luna", "ok luna", "okay luna", "hello luna",
    "lunar", "hey lunar", "ok lunar", "okay lunar", "hello lunar",
    "loona", "hey loona", "ok loona", "okay loona", "hello loona",
    "loonar", "hey loonar", "ok loonar", "okay loonar", "hello loonar"
]

# edge-tts voice — pick your favourite. Try these for natural tone:
#   en-US-AriaNeural       (warm female, US)
#   en-US-JennyNeural      (friendly female, US)   <- Alexa-like
#   en-US-AvaMultilingualNeural (very natural, newest)
#   en-IN-NeerjaNeural     (Indian female, basic)
#   en-IN-PrabhatNeural    (Indian male)
#   en-GB-SoniaNeural      (British female)
# Migrate configs if they exist in CWD but not in AppData LUNA_USER_DIR
for old_name, new_path in [("voice_config.txt", VOICE_CONFIG_PATH), ("stt_config.txt", STT_CONFIG_PATH)]:
    if os.path.exists(old_name) and not os.path.exists(new_path):
        try:
            import shutil
            shutil.copy(old_name, new_path)
        except Exception:
            pass

TTS_VOICE  = "en-IN-NeerjaNeural"   # Indian female voice
wake_listener_instance = None
if os.path.exists(VOICE_CONFIG_PATH):
    try:
        with open(VOICE_CONFIG_PATH, "r") as f:
            v = f.read().strip()
            if v:
                TTS_VOICE = v
    except Exception as e:
        print("[Config] Error reading voice config:", e)

TTS_RATE   = "+20%"                    # 20% faster than default
TTS_PITCH  = "+1Hz"                    # tiny pitch lift = friendlier
STT_LANGUAGE = "en-IN"                 # Indian English for Google STT
TTS_ENABLED = True                     # Voice feedback toggle

STT_ENGINE = "whisper_local"           # Default STT Engine: whisper_local, google, groq
if os.path.exists(STT_CONFIG_PATH):
    try:
        with open(STT_CONFIG_PATH, "r") as f:
            s = f.read().strip().lower()
            if s in ("google", "whisper_local", "groq", "elevenlabs"):
                STT_ENGINE = s
    except Exception as e:
        print("[Config] Error reading STT config:", e)

# Smart-home device map — fill in IDs from Tuya IoT platform
SMART_DEVICES = {
    # "name user speaks": { "id": "bbxxxx", "ip": "192.168.1.xx", "key": "xxxx", "ver": "3.3" }
    # e.g.
    # "bedroom light": {"id": "bfxxxxxxxxxxxxxxxxxx", "ip": "192.168.1.50", "key": "abcd1234", "ver": "3.3"},
    # "fan":           {"id": "bfyyyyyyyyyyyyyyyyyy", "ip": "192.168.1.51", "key": "efgh5678", "ver": "3.3"},
}

from music_player import MusicPlayer

# ------------------ GLOBAL STATE ------------------
SetLogLevel(-1)
pygame.mixer.pre_init(frequency=24000, size=-16, channels=1, buffer=512)
pygame.init()
pygame.mixer.init()
speech_channel = pygame.mixer.Channel(5)

groq_client = Groq(api_key=GROQ_API_KEY)
music_player = MusicPlayer()

stop_speaking = threading.Event()
is_speaking   = threading.Event()
is_busy       = threading.Event()
stop_task     = threading.Event()
last_interaction = time.time()

# ------------------ WIDGET IPC ------------------
import socket
import subprocess
import atexit

WIDGET_IP = "127.0.0.1"
WIDGET_PORT = 5555
widget_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
widget_process = None
_widget_should_run = True

def send_widget_state(state: str, rms: float = 0.0):
    try:
        msg = f"{state}:{rms}".encode("utf-8")
        widget_sock.sendto(msg, (WIDGET_IP, WIDGET_PORT))
    except Exception:
        pass

def start_widget():
    global widget_process, _widget_should_run
    _widget_should_run = True
    if widget_process is not None and widget_process.poll() is None:
        return # Already running
    try:
        import sys
        widget_process = subprocess.Popen(
            [sys.executable, "widget.py"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except Exception as e:
        print(f"[Widget] failed to start: {e}")

def _widget_watchdog():
    """Background thread that auto-restarts widget if it crashes."""
    global widget_process
    while _widget_should_run:
        time.sleep(5)
        if _widget_should_run and widget_process and widget_process.poll() is not None:
            print("[Widget] crashed — restarting...")
            start_widget()

@atexit.register
def kill_widget():
    global widget_process, _widget_should_run
    _widget_should_run = False
    if widget_process:
        try:
            if os.name == 'nt':
                subprocess.run(
                    ['taskkill', '/F', '/T', '/PID', str(widget_process.pid)],
                    capture_output=True, timeout=5
                )
            else:
                widget_process.kill()
        except Exception:
            pass
        widget_process = None

# ------------------ PERSONALITY ------------------
GREETINGS = [
    "Hey! What's up?", "Yes, I'm here!", "What can I do for you?",
    "I'm listening!", "Hey there! How can I help?", "At your service!",
]
CONFIRMATIONS = ["Done!", "Got it!", "Sure thing!", "All set!", "On it!"]
FAREWELLS = ["See you later!", "Goodbye!", "Take care!", "Bye bye!"]

def time_greeting():
    hour = int(time.strftime("%H"))
    if hour < 12:
        return "Good morning!"
    elif hour < 17:
        return "Good afternoon!"
    elif hour < 21:
        return "Good evening!"
    else:
        return "Hey, burning the midnight oil?"

def return_greeting():
    global last_interaction
    gap = time.time() - last_interaction
    last_interaction = time.time()
    if gap > 3600:
        return "Welcome back! It's been a while."
    elif gap > 1800:
        return "Hey, missed you!"
    else:
        return random.choice(GREETINGS)

def contains_interrupt_word(txt: str, words_list) -> bool:
    # Use word boundary checks to avoid substring matches like "stop" in "desktop"
    for word in words_list:
        if ' ' in word:
            # Multi-word phrase check (e.g. "shut up", "band karo")
            if word in txt:
                return True
        else:
            # Single word check with word boundaries
            if re.search(r'\b' + re.escape(word) + r'\b', txt):
                return True
    return False

# ------------------ WAKE CHIME ------------------
def _make_chime():
    """Generate a pleasant 2-tone chime sound."""
    sr_hz = 44100
    dur = 0.12
    t = np.linspace(0, dur, int(sr_hz * dur), False)
    tone = np.sin(2 * np.pi * 880 * t) * 0.25 + np.sin(2 * np.pi * 1320 * t) * 0.2
    fade = np.linspace(0, 1, len(tone))
    tone = tone * fade * fade[::-1]
    samples = (tone * 32767).astype(np.int16)
    stereo = np.column_stack([samples, samples])
    return pygame.sndarray.make_sound(stereo)

try:
    WAKE_CHIME = _make_chime()
except Exception:
    WAKE_CHIME = None

def play_chime():
    if WAKE_CHIME:
        try:
            WAKE_CHIME.play()
        except Exception:
            pass

# ------------------ PRE-CACHED AUDIO --------------

def pre_generate_audio(force: bool = False):
    """Generate common phrases at startup for zero-latency playback.
    If force=True, regenerate all cached audio (e.g. after voice change)."""
    phrases = {
        "yes": "Yes?",
        "greeting_morning": "Good morning!",
        "greeting_afternoon": "Good afternoon!",
        "greeting_evening": "Good evening!",
        "done": "Done!",
        "got_it": "Got it!",
        "online": "Luna online.",
        "searching": "Let me check that.",
    }
    os.makedirs(CACHE_DIR, exist_ok=True)
    bundled_cache_dir = get_bundled_path("audio_cache")
    for key, text in phrases.items():
        path = os.path.join(CACHE_DIR, f"{key}.mp3")
        if force and os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass
        if not os.path.exists(path):
            copied = False
            if bundled_cache_dir and os.path.isdir(bundled_cache_dir):
                bundled_file = os.path.join(bundled_cache_dir, f"{key}.mp3")
                if os.path.exists(bundled_file):
                    try:
                        import shutil
                        shutil.copy(bundled_file, path)
                        copied = True
                    except Exception:
                        pass
            if not copied:
                try:
                    asyncio.run(_tts_to_file(text, path))
                except Exception:
                    pass

def speak_cached(key):
    """Play a pre-generated audio file — near-zero latency."""
    path = os.path.join(CACHE_DIR, f"{key}.mp3")
    if os.path.exists(path):
        is_speaking.set()
        try:
            try:
                music_player.duck()
            except Exception:
                pass
            sound = pygame.mixer.Sound(path)
            speech_channel.stop()
            channel = speech_channel.play(sound)
            if not channel:
                channel = sound.play()
            start_play = time.time()
            while channel.get_busy():
                if stop_speaking.is_set():
                    channel.stop()
                    break
                if time.time() - start_play > 60.0:
                    channel.stop()
                    break
                pygame.time.wait(20)
        finally:
            is_speaking.clear()
            try:
                music_player.unduck()
            except Exception:
                pass
        return True
    return False

# ================================================================
# 1)  FAST STREAMING TTS  (edge-tts → pygame, sentence-by-sentence)
# ================================================================
# SSML emotional styles for JennyNeural
# Map context to voice emotion
EMOTION_MAP = {
    "greeting":  "friendly",
    "weather":   "chat",
    "news":      "newscast",
    "error":     "customerservice",
    "confirm":   "assistant",
    "farewell":  "friendly",
    "joke":      "cheerful",
    "default":   "chat",
}
_current_emotion = "chat"

def set_emotion(context: str):
    """Set TTS emotion for next speech."""
    global _current_emotion
    _current_emotion = EMOTION_MAP.get(context, "chat")

async def _tts_to_file(text: str, path: str, emotion: str = None):
    """Generate speech — dynamically switches voice for bilingual Indian speech."""
    # Strip markdown formatting so TTS does not speak characters like '*' or '#'
    clean_text = text.replace("*", "").replace("#", "")
    
    # Adjust rate based on text length
    words = len(clean_text.split())
    rate = "+10%" if words < 5 else TTS_RATE if words < 20 else "+15%"
    
    # Detect Devanagari script (Hindi characters)
    has_hindi = any(0x0900 <= ord(c) <= 0x097F for c in clean_text)
    
    if has_hindi:
        # Switch to Indian Hindi voice dynamically based on female/male selection
        if TTS_VOICE in ("en-IN-PrabhatNeural", "hi-IN-MadhurNeural"):
            voice = "hi-IN-MadhurNeural"      # Indian Hindi Male
        else:
            voice = "hi-IN-SwaraNeural"       # Indian Hindi Female (Default fallback)
    else:
        voice = TTS_VOICE
        
    comm = edge_tts.Communicate(clean_text, voice, rate=rate, pitch=TTS_PITCH)
    await comm.save(path)

def _play_mp3_blocking(path: str):
    try:
        send_widget_state("speaking")
        sound = pygame.mixer.Sound(path)
        speech_channel.stop()
        channel = speech_channel.play(sound)
        if not channel:
            channel = sound.play()
        start_play = time.time()
        import random
        while channel.get_busy():
            if stop_speaking.is_set():
                channel.stop()
                break
            # Send reactive RMS speech pulse so orb dances dynamically while Luna speaks
            speech_rms = float(random.randint(1200, 3200))
            send_widget_state("speaking", speech_rms)
            if time.time() - start_play > 60.0:
                print("[TTS] Safety watchdog: playback exceeded 60s limit. Forcing stop.")
                channel.stop()
                break
            pygame.time.wait(40)
    finally:
        send_widget_state("idle")
        # Try to delete with retries to handle Windows file locking delays
        for _ in range(5):
            try:
                if os.path.exists(path):
                    os.remove(path)
                break
            except Exception:
                time.sleep(0.1)

def barge_in_interruption_listener():
    """Background listener while assistant is speaking. Halts speech if user says 'stop'."""
    global wake_listener_instance
    if not wake_listener_instance:
        return
    wl = wake_listener_instance

    # Drain stale audio to start clean
    while not wl.q.empty():
        try:
            wl.q.get_nowait()
        except queue.Empty:
            break

    engine = _get_luna_stt_engine()
    interruption_triggers = ["stop", "stop speaking", "luna stop", "stop luna", "quiet", "shut up", "pause"]
    interruption_blocks = []
    speech_started = False
    silence_blocks = 0

    while is_speaking.is_set():
        try:
            data = wl.q.get(timeout=0.1)
        except queue.Empty:
            continue

        audio_float = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
        is_user_speaking = False
        if HAS_TORCH and engine and engine.vad_model:
            with torch.no_grad():
                for offset in [0, 512]:
                    chunk = audio_float[offset:offset+512]
                    if len(chunk) == 512:
                        tensor_audio = torch.from_numpy(chunk).unsqueeze(0)
                        try:
                            speech_prob = engine.vad_model(tensor_audio, SAMPLE_RATE).item()
                        except Exception:
                            speech_prob = 0.0
                        if speech_prob > 0.40:
                            is_user_speaking = True
                            break
        else:
            rms = np.sqrt(np.mean(audio_float**2))
            if rms > 0.025:
                is_user_speaking = True

        if is_user_speaking:
            if not speech_started:
                speech_started = True
            silence_blocks = 0
            interruption_blocks.append(data)
        else:
            if speech_started:
                silence_blocks += 1
                interruption_blocks.append(data)

        if speech_started and silence_blocks >= 8:  # ~500ms post-speech cutoff for fast interruption
            try:
                raw_bytes = b"".join(interruption_blocks)
                audio_data = sr.AudioData(raw_bytes, SAMPLE_RATE, 2)
                text = transcribe_audio_google_with_whisper_fallback(audio_data)
                if text:
                    txt_clean = text.lower().strip()
                    if any(w in txt_clean for w in interruption_triggers):
                        print(f"[Interruption Triggered] User said '{text}'. Stopping speech immediately.")
                        stop_speaking.set()
                        is_speaking.clear()
                        play_chime()
                        break
            except Exception:
                pass
            interruption_blocks = []
            speech_started = False
            silence_blocks = 0

def speak(text: str):
    """Non-blocking: sends text to chat UI immediately, then runs TTS and playback in a background thread."""
    if not text:
        return
    
    try:
        from dashboard import broadcast_event
        broadcast_event("chat_token", {"text": text + " "})
    except Exception:
        pass

    import dashboard
    if not getattr(dashboard, 'AI_ACTIVE', False) or not TTS_ENABLED:
        return

    is_speaking.set()
    threading.Thread(target=barge_in_interruption_listener, daemon=True).start()

    def _bg_speak():
        stop_speaking.clear()
        try:
            fd, path = tempfile.mkstemp(suffix=".mp3")
            os.close(fd)
            asyncio.run(_tts_to_file(text, path))
            try:
                music_player.duck()
            except Exception:
                pass
            _play_mp3_blocking(path)
        except Exception as e:
            print("[TTS] error:", e)
        finally:
            is_speaking.clear()
            try:
                music_player.unduck()
            except Exception:
                pass

    threading.Thread(target=_bg_speak, daemon=True).start()

def speak_stream(text_iter):
    """
    Consume an iterator/generator of text chunks,
    buffer into sentences, speak each as soon as ready in the background. Auto-ducks music.
    Blocks the caller thread only until text generation finishes, allowing instant chat UI resolution.
    """
    if not TTS_ENABLED:
        # Just consume the iterator to trigger SSE broadcasts, but don't speak
        for _ in text_iter:
            pass
        return

    stop_speaking.clear()
    is_speaking.set()
    threading.Thread(target=barge_in_interruption_listener, daemon=True).start()
    buf = ""
    sentence_end = re.compile(r"([.!?।,;:]|\n)")
    audio_queue: "queue.Queue[str]" = queue.Queue()

    def producer():
        nonlocal buf
        try:
            for chunk in text_iter:
                if stop_speaking.is_set():
                    break
                if not chunk:
                    continue
                buf += chunk
                while True:
                    m = sentence_end.search(buf)
                    if not m:
                        break
                    end = m.end()
                    sentence = buf[:end].strip()
                    buf = buf[end:]
                    if len(sentence) < 2:
                        continue
                    fd, p = tempfile.mkstemp(suffix=".mp3")
                    os.close(fd)
                    try:
                        asyncio.run(_tts_to_file(sentence, p))
                        audio_queue.put(p)
                    except Exception as e:
                        print("[TTS-stream] synth err:", e)
                        if os.path.exists(p):
                            try:
                                os.remove(p)
                            except Exception:
                                pass
            tail = buf.strip()
            if tail and not stop_speaking.is_set():
                fd, p = tempfile.mkstemp(suffix=".mp3")
                os.close(fd)
                try:
                    asyncio.run(_tts_to_file(tail, p))
                    audio_queue.put(p)
                except Exception as e:
                    print("[TTS-stream] tail err:", e)
                    if os.path.exists(p):
                        try:
                            os.remove(p)
                        except Exception:
                            pass
        finally:
            audio_queue.put(None)

    prod_thread = threading.Thread(target=producer, daemon=True)
    prod_thread.start()

    def consumer():
        try:
            try:
                music_player.duck()
            except Exception:
                pass
            while True:
                if stop_speaking.is_set():
                    while True:
                        try:
                            p = audio_queue.get_nowait()
                            if p and os.path.exists(p):
                                os.remove(p)
                            if p is None:
                                break
                        except queue.Empty:
                            break
                    break
                try:
                    path = audio_queue.get(timeout=1.0)
                except queue.Empty:
                    if not prod_thread.is_alive():
                        break
                    continue
                if path is None:
                    break
                _play_mp3_blocking(path)
        finally:
            is_speaking.clear()
            try:
                music_player.unduck()
            except Exception:
                pass

    cons_thread = threading.Thread(target=consumer, daemon=True)
    cons_thread.start()

    # Block the caller thread ONLY until all text has been generated and queued
    prod_thread.join()

# ================================================================
# 2)  GROQ (Llama 3.3 70B) — streaming wrapper
# ================================================================
SYSTEM_INSTRUCTION = (
    "You are Luna, a warm and witty AI assistant. Think Siri meets a best friend. "
    "Rules: "
    "1) Keep answers SHORT, 1-2 sentences for simple questions, 3 max for complex ones. "
    "2) Sound human. Use contractions like I'll, you're, it's, that's. "
    "3) Show personality. Be warm, occasionally funny, never robotic. "
    "4) For facts, be concise and confident. "
    "5) Never use markdown, lists, bullets, asterisks, or emojis. "
    "6) Vary your sentence starters. Don't always begin with Sure or Alright. "
    "7) Match the user's energy. Casual question equals casual answer. "
    "8) BILINGUAL RULE: If the user addresses you in Hindi or Hinglish (e.g. 'mumbai ka weather kaisa hai'), "
    "   you MUST reply in fluent, natural Hindi using the Devanagari script (e.g. 'मुंबई में आज मौसम बहुत सुहावना है।'). "
    "   If they speak in English, reply in English. Never write Hinglish in Latin script."
)

from memory_manager import load_facts, save_fact, load_chat_history, save_chat_history

# Conversation memory — last 10 messages for context
chat_history = load_chat_history()
MAX_HISTORY = 10

def _get_system_prompt():
    facts = load_facts()
    if facts:
        facts_str = "\n".join(f"- {f}" for f in facts)
        return SYSTEM_INSTRUCTION + f"\n\nHere is what you know about the user:\n{facts_str}"
    return SYSTEM_INSTRUCTION

def groq_stream(prompt: str):
    """Yield text chunks with conversation memory + real-time web search."""
    chat_history.append({"role": "user", "content": prompt})
    # Trim history
    while len(chat_history) > MAX_HISTORY:
        chat_history.pop(0)
    save_chat_history(chat_history)

    # Check if this needs live web data (protect from crash)
    search_context = ""
    try:
        search_context = search_for_prompt(prompt) or ""
    except Exception as e:
        print(f"[Search] error: {e}")

    if search_context:
        # Quick spoken feedback so user knows Luna is working
        speak_cached("searching")  # will use pre-gen if exists, else skip

    system_prompt = _get_system_prompt()

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(chat_history)

    # If we have search results, inject them as a separate system message
    # right before the user's question — this forces the LLM to pay attention
    if search_context:
        messages.append({
            "role": "system",
            "content": (
                "LIVE WEB SEARCH RESULTS (just fetched — these are real-time and accurate):\n"
                + search_context + "\n\n"
                "INSTRUCTIONS: Answer the user's question using ONLY the search results above. "
                "State the key facts directly — scores, numbers, names, winners. "
                "Do NOT say 'according to search results' or 'based on my search'. "
                "Just answer naturally as if you know it. Keep it short and direct."
            )
        })
        # Re-add the user's question after the search context
        messages.append({"role": "user", "content": prompt})

    full_response = ""
    try:
        stream = groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.6,
            max_tokens=300,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                text = delta.content.replace("*", "").replace("#", "")
                full_response += text
                try:
                    from dashboard import broadcast_event
                    broadcast_event("chat_token", {"text": text})
                except Exception:
                    pass
                yield text
        # Save response to history
        if full_response:
            chat_history.append({"role": "assistant", "content": full_response})
            save_chat_history(chat_history)
    except Exception as e:
        print("[Groq] error:", e)
        error_msg = "Sorry, I couldn't reach my brain just now."
        try:
            from dashboard import broadcast_event
            broadcast_event("chat_token", {"text": error_msg})
        except Exception:
            pass
        yield error_msg
    finally:
        # ALWAYS broadcast chat_done — prevents chat from hanging forever
        try:
            from dashboard import broadcast_event
            broadcast_event("chat_done", {})
        except Exception:
            pass

def groq_vision_stream(prompt: str, base64_image: str):
    """Yield text chunks from Groq Vision model."""
    try:
        stream = groq_client.chat.completions.create(
            model=GROQ_VISION_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": _get_system_prompt()
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{base64_image}",
                            },
                        },
                    ],
                }
            ],
            temperature=0.4,
            max_tokens=250,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                text = delta.content.replace("*", "").replace("#", "")
                yield text
    except Exception as e:
        print("[Groq Vision] error:", e)
        yield "Sorry, I couldn't process the image."

# ================================================================
# 3)  SMART HOME  (Tuya / Smart Life)
# ================================================================
def smart_home_control(command: str) -> bool:
    """Return True if we handled a smart-home command."""
    if not TUYA_AVAILABLE or not SMART_DEVICES:
        return False
    cmd = command.lower()
    on   = any(k in cmd for k in ["turn on", "switch on", "power on", "on the"])
    off  = any(k in cmd for k in ["turn off", "switch off", "power off", "off the"])
    if not (on or off):
        return False

    # find which device the user mentioned
    target = None
    for name in SMART_DEVICES:
        if name in cmd or all(w in cmd for w in name.split()):
            target = name
            break
    # fall back to generic keywords
    if not target:
        for name in SMART_DEVICES:
            for kw in name.split():
                if kw in cmd:
                    target = name
                    break
            if target:
                break
    if not target:
        speak("Which device should I control?")
        return True

    info = SMART_DEVICES[target]
    try:
        d = tinytuya.OutletDevice(info["id"], info["ip"], info["key"])
        d.set_version(float(info.get("ver", 3.3)))
        d.set_status(True if on else False)
        speak(f"{'Turning on' if on else 'Turning off'} {target}.")
    except Exception as e:
        print("[Tuya] err:", e)
        speak(f"I couldn't reach {target}.")
    return True

# ================================================================
# 4)  FAST WEBSITE OPENER
# ================================================================
QUICK_SITES = {
    "youtube": "https://youtube.com", "yt": "https://youtube.com",
    "google": "https://google.com",
    "gmail": "https://mail.google.com", "mail": "https://mail.google.com",
    "maps": "https://maps.google.com", "google maps": "https://maps.google.com",
    "whatsapp": "https://web.whatsapp.com",
    "instagram": "https://instagram.com", "insta": "https://instagram.com",
    "facebook": "https://facebook.com", "fb": "https://facebook.com",
    "twitter": "https://x.com", "x": "https://x.com",
    "github": "https://github.com",
    "chatgpt": "https://chat.openai.com", "gpt": "https://chat.openai.com",
    "gemini": "https://gemini.google.com",
    "netflix": "https://netflix.com",
    "amazon": "https://amazon.in",
    "flipkart": "https://flipkart.com",
    "spotify": "https://open.spotify.com",
    "linkedin": "https://linkedin.com",
    "reddit": "https://reddit.com",
    "wikipedia": "https://wikipedia.org",
    
}

def _alive(url, timeout=0.7):
    try:
        r = requests.head(url, timeout=timeout, allow_redirects=True)
        return 200 <= r.status_code < 400
    except Exception:
        try:
            r = requests.get(url, timeout=timeout, allow_redirects=True, stream=True)
            return 200 <= r.status_code < 400
        except Exception:
            return False

def open_website(phrase: str):
    phrase = re.sub(r"\b(website|site|official|page|the|dot com)\b", "", phrase).strip()
    if not phrase:
        speak("Which website?")
        return

    # 1) quick lookup
    if phrase in QUICK_SITES:
        speak(f"Opening {phrase}")
        webbrowser.open(QUICK_SITES[phrase])
        return

    # 2) already dotted?
    if "." in phrase:
        url = phrase if phrase.startswith("http") else "https://" + phrase.replace(" ", "")
        speak(f"Opening {phrase}")
        webbrowser.open(url)
        return

    compact = phrase.replace(" ", "")
    tlds = [".com", ".in", ".co.in", ".ac.in", ".org", ".io", ".app", ".net"]
    candidates = [compact + t for t in tlds]

    # parallel fast probe
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(candidates)) as ex:
        futs = {ex.submit(_alive, "https://" + c): c for c in candidates}
        try:
            for fut in concurrent.futures.as_completed(futs, timeout=1.2):
                if fut.result():
                    dom = futs[fut]
                    speak(f"Opening {phrase}")
                    webbrowser.open("https://" + dom)
                    return
        except concurrent.futures.TimeoutError:
            pass

    # 3) search fallback: find top result on Google/DuckDuckGo
    try:
        from web_search import get_first_search_link
        from urllib.parse import urlparse
        # Search for phrase + " official website" to get the absolute best link
        link = get_first_search_link(phrase + " official website")
        if link:
            parsed_domain = urlparse(link).netloc.replace("www.", "")
            speak(f"Opening the website for {phrase} ({parsed_domain})")
            webbrowser.open(link)
            return
    except Exception as e:
        print(f"[OpenWebsite] Search fallback error: {e}")

    # 4) final optimistic fallback
    speak(f"Opening {phrase}")
    webbrowser.open("https://" + compact + ".com")

# ================================================================
# 5)  WEATHER / NEWS / SYSTEM
# ================================================================
def get_weather(city=None):
    if not WEATHER_API_KEY:
        speak("Please add a weather API key to get weather updates.")
        return
    city = city or DEFAULT_CITY
    try:
        r = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": city, "appid": WEATHER_API_KEY, "units": "metric"},
            timeout=5)
        if r.ok:
            d = r.json()
            temp = round(d["main"]["temp"])
            feels = round(d["main"]["feels_like"])
            humidity = d["main"]["humidity"]
            desc = d["weather"][0]["description"]
            wind = round(d["wind"]["speed"] * 3.6)  # m/s to km/h
            city_name = d.get("name", city)
            
            response = (f"Currently in {city_name}, it's {temp} degrees "
                       f"with {desc}. Feels like {feels} degrees. "
                       f"Humidity is {humidity} percent and wind speed is {wind} kilometers per hour.")
            speak(response)
        else:
            err = r.json().get('message', 'unknown')
            print(f"[Weather] Error: {err}")
            speak(f"Couldn't get weather for {city}. {err}")
    except Exception as e:
        print(f"[Weather] error: {e}")
        speak("Weather service is unavailable.")

def get_news(topic=None):
    try:
        if topic:
            r = requests.get(
                "https://newsapi.org/v2/everything",
                params={"q": topic, "sortBy": "relevancy", "pageSize": 5, "language": "en", "apiKey": NEWS_API_KEY},
                timeout=4)
        else:
            # Try top-headlines first
            r = requests.get(
                "https://newsapi.org/v2/top-headlines",
                params={"country": "in", "pageSize": 5, "apiKey": NEWS_API_KEY},
                timeout=4)
            
        data = r.json()
        arts = data.get("articles", []) if r.ok else []

        # Fallback to /everything if top-headlines returns empty (when no topic)
        if not arts and not topic:
            r = requests.get(
                "https://newsapi.org/v2/everything",
                params={"q": "India today", "sortBy": "publishedAt",
                        "pageSize": 5, "language": "en", "apiKey": NEWS_API_KEY},
                timeout=4)
            data = r.json()
            if not r.ok:
                err = data.get('message', 'unknown error')
                print(f"[News API] Error {r.status_code}: {err}")
                speak(f"News API error: {err}")
                return
            arts = data.get("articles", [])

        if not arts:
            speak(f"No news available right now for {topic}." if topic else "No news available right now.")
            return

        set_emotion("news")
        # Build a single response string so speak() is called only ONCE
        # (each speak() sends chat_done which terminates the SSE connection)
        parts = []
        parts.append(f"Here are the top headlines about {topic}." if topic else "Here are the top headlines.")
        for a in arts[:3]:
            t = a.get("title", "")
            desc = a.get("description", "")
            if t:
                clean_title = t.rsplit(" - ", 1)[0]
                parts.append(clean_title)
                if desc and len(desc) > 20:
                    short_desc = desc.split('.')[0] + '.'
                    parts.append(short_desc[:150])
        
        full_response = " ... ".join(parts)
        speak(full_response)
    except Exception as e:
        print(f"[News] error: {e}")
        speak("News service is unavailable.")

def shutdown_pc():
    speak("Shutting down. Goodbye!")
    os.system("shutdown /s /t 1" if os.name == "nt" else "shutdown -h now")

def restart_pc():
    speak("Restarting now.")
    os.system("shutdown /r /t 1" if os.name == "nt" else "reboot")

def lock_pc():
    if os.name == "nt":
        speak("Locking up.")
        ctypes.windll.user32.LockWorkStation()
    else:
        speak("Lock not supported on this OS.")

def tell_time():
    speak(time.strftime("It's %I:%M %p."))

def tell_date():
    speak(time.strftime("Today is %A, %B %d."))

def speak_morning_briefing():
    """Compiles a warm, bilingual morning brief of weather and reminders."""
    greeting = time_greeting()
    speak(f"{greeting} Abhishek. Welcome to your workspace HUD. Let me load your daily status.")
    
    # 1. Weather
    try:
        get_weather(DEFAULT_CITY)
    except Exception:
        pass
        
    
    # 3. Reminders
    try:
        from reminder_engine import list_reminders
        rem_msg = list_reminders()
        speak(f"Regarding reminders: {rem_msg}")
    except Exception as e:
        print("[Briefing] reminders error:", e)
        
    # 4. CPU/RAM Health
    try:
        from pc_stats import handle_pc_stats
        health = handle_pc_stats("brief")
        speak(f"System health report: {health}")
    except Exception:
        pass
        
    speak("Your workspace is fully initialized. Say 'Focus Mode' or start a focus soundscape to get started!")


# ================================================================
# 6)  COMMAND ROUTER
# ================================================================
def process_command_with_done(c: str, source: str = "voice"):
    """Wrapper: runs process_command and ALWAYS broadcasts chat_done at the end.
    Use this for commands from the chat UI so the SSE connection closes properly."""
    try:
        process_command(c, source=source)
    finally:
        try:
            from dashboard import broadcast_event
            broadcast_event("chat_done", {})
        except Exception:
            pass

def process_command(c: str, source: str = "voice"):
    if not c:
        return
        
    # Extract relational facts from the raw command before cleaning
    try:
        from memory_manager import extract_relational_facts
        extract_relational_facts(c)
    except Exception as e:
        print("[Memory Engine] Fact extraction error:", e)

    cl = c.lower().strip()
    # Un-concatenate fast-speech tokens (e.g., 'lunaset' -> 'luna set', 'lunaopen' -> 'luna open')
    cl = re.sub(r'\b(luna|lunar|loona|loonar)([a-z]+)\b', r'\1 \2', cl, flags=re.IGNORECASE)
    cl = re.sub(r'\b([a-z]+)(luna|lunar|loona|loonar)\b', r'\1 \2', cl, flags=re.IGNORECASE)
    # Strip wake word from anywhere: 'open gmail luna' -> 'open gmail'
    for w in sorted(WAKE_WORDS, key=len, reverse=True):
        cl = re.sub(rf'\b{re.escape(w)}\b', "", cl).strip()
    # Strip leading/trailing punctuation from STT (Whisper adds commas, periods, quotes)
    cl = cl.strip('.,!?;:"\'-')
    # Clean up extra spaces
    cl = re.sub(r'\s+', ' ', cl).strip()
    
    # Common STT errors
    cl = re.sub(r'\bright\b', 'write', cl)
    for word, digit in [("one hundred", "100"), ("a hundred", "100"), ("hundred", "100"),
                        ("zero", "0"), ("ten", "10"), ("twenty", "20"), ("thirty", "30"),
                        ("forty", "40"), ("fifty", "50"), ("sixty", "60"), ("seventy", "70"),
                        ("eighty", "80"), ("ninety", "90")]:
        cl = re.sub(rf'\b{word}\b', digit, cl)
        
    # Fix STT accent anomalies where "seventy" sounds like "seven twenty" (720)
    # or "to 70" is heard as "2 70" or "270"
    for misheard, correct in [("720", "70"), ("seven twenty", "70"), 
                              ("620", "60"), ("six twenty", "60"),
                              ("520", "50"), ("five twenty", "50"),
                              ("820", "80"), ("eight twenty", "80"),
                              ("920", "90"), ("nine twenty", "90"),
                              ("420", "40"), ("four twenty", "40"),
                              ("320", "30"), ("three twenty", "30"),
                              ("270", "70"), ("two seventy", "70"),
                              ("250", "50"), ("two fifty", "50"),
                              ("260", "60"), ("two sixty", "60"),
                              ("280", "80"), ("two eighty", "80"),
                              ("290", "90"), ("two ninety", "90"),
                              ("240", "40"), ("two forty", "40"),
                              ("230", "30"), ("two thirty", "30"),
                              ("220", "20"), ("two twenty", "20")]:
        cl = re.sub(rf'\b{misheard}\b', correct, cl)
    # Fix Indian accent / phonetic STT anomalies for key terms (UIDAI, IGNTU, MPONLINE, etc.)
    phonetic_mappings = [
        # UIDAI corrections
        (r'\buidda\s+ai\b', 'uidai'),
        (r'\buida\s+ai\b', 'uidai'),
        (r'\buidei\b', 'uidai'),
        (r'\bui\s+di\s+ai\b', 'uidai'),
        (r'\bu\s+i\s+d\s+a\s+i\b', 'uidai'),
        # IGNTU corrections
        (r'\big\s+ntu\b', 'igntu'),
        (r'\bijnto\b', 'igntu'),
        (r'\bignto\b', 'igntu'),
        (r'\big\s+nto\b', 'igntu'),
        (r'\big\s+and\s+t\.?u\.?\b', 'igntu'),
        (r'\bij\s+ntu\b', 'igntu'),
        # MPONLINE corrections
        (r'\bmp\s+online\b', 'mponline'),
        (r'\bpamp\s+online\b', 'mponline'),
        (r'\bpentnamp\s+online\b', 'mponline'),
        # Hinglish command fillers / tail corrections
        (r'\bband\s+kardot\b', 'band karo'),
        (r'\bband\s+kardo\b', 'band karo'),
        (r'\bopen\s+kharo\b', 'open'),
        (r'\bopen\s+karo\b', 'open'),
        (r'\bkharo\s+do\b', 'open'),
        # Bluetooth / WiFi / System control corrections
        (r'\bgooch\s+gooch\b', 'bluetooth'),
        (r'\bgooch\b', 'bluetooth'),
        (r'\barnon\b', 'turn on'),
        (r'\bblue\s+tooth\b', 'bluetooth'),
        (r'\bwi\s+fi\b', 'wifi'),
        (r'\bhot\s+spot\b', 'hotspot'),
        # Diagnostics / memory hog mappings
        (r'\bhappy\s+living\s+memory\b', 'which app is using memory'),
        (r'\bhappy\s+living\s+cpu\b', 'what is using cpu'),
        (r'\bhappy\s+living\b', 'which app is using'),
        # Show desktop mishearings
        (r'\b(slow|so|sore|shoo|sho|low)\s+desktop\b', 'show desktop'),
        # Chrome switch mishearings
        (r'\bstucrum\b', 'switch to chrome'),
        (r'\bswitch\s+to\s+groom\b', 'switch to chrome'),
        (r'\bswitch\s+to\s+crore\b', 'switch to chrome'),
        (r'\bopen\s+groom\b', 'open chrome'),
        (r'\bopen\s+crore\b', 'open chrome'),
        (r'\bopen\s+crore\b', 'open chrome'),
        (r'\bnew\s+crore\b', 'open chrome'),
        # Office app opening/closing phonetic corrections
        (r'\bopen\s+(a\s+)?miss\s+world\b', 'open ms word'),
        (r'\bopen\s+microsoft\s+world\b', 'open microsoft word'),
        (r'\bopen\s+(m\s+s\s+world|ms\s+world|mse\s+world|mse\s+word)\b', 'open ms word'),
        (r'\bopen\s+world\b', 'open word'),
        (r'\bopen\s+(axle|xcl)\b', 'open excel'),
        (r'\bclose\s+(a\s+)?miss\s+world\b', 'close ms word'),
        (r'\bclose\s+microsoft\s+world\b', 'close microsoft word'),
        (r'\bclose\s+world\b', 'close word'),
        (r'\bclose\s+(axle|xcl)\b', 'close excel'),
    ]
    for pattern, replacement in phonetic_mappings:
        cl = re.sub(pattern, replacement, cl)

    if not cl:
        set_emotion("greeting")
        speak(return_greeting())
        return
    print(f"[CMD] {cl}")

    # Custom Handlers:
    # Widget positioning commands
    if "widget" in cl and ("move" in cl or "set" in cl or "position" in cl or "put" in cl):
        if "top left" in cl or "upper left" in cl:
            send_widget_state("pos:top-left")
            speak("Moved widget to top left.")
            return
        elif "top right" in cl or "upper right" in cl:
            send_widget_state("pos:top-right")
            speak("Moved widget to top right.")
            return
        elif "bottom left" in cl or "lower left" in cl:
            send_widget_state("pos:bottom-left")
            speak("Moved widget to bottom left.")
            return
        elif "bottom right" in cl or "lower right" in cl:
            send_widget_state("pos:bottom-right")
            speak("Moved widget to bottom right.")
            return
        elif "center" in cl or "middle" in cl:
            send_widget_state("pos:center")
            speak("Moved widget to center.")
            return

    # 1. Morning Briefing
    if "good morning" in cl or "suprabhat" in cl or "morning briefing" in cl or "morning brief" in cl:
        speak_morning_briefing()
        return

    # 2. Focus Mode / Soundscapes
    if "focus" in cl or "soundscape" in cl or "lofi beats" in cl or "binaural beats" in cl or "focus mode" in cl:
        focus_type = "binaural"
        if "rain" in cl:
            focus_type = "rain"
        elif "lofi" in cl or "beat" in cl:
            focus_type = "lofi"
            
        try:
            music_player.stop()
        except Exception:
            pass
            
        music_player.play_focus_soundscape(focus_type, speak)
        return

    # ── Workspace commands (must be BEFORE generic open handler) ───────────
    # Match: "open coding workspace", "launch my gaming rig", "start study workspace",
    #        "deploy coding workspace", "open workspace coding", etc.
    WORKSPACE_CATEGORIES = ['coding', 'gaming', 'video editing', 'office', 'streaming', 'study', 'custom']
    workspace_match = None
    
    # Pattern 1: "open/launch/start/deploy [name] workspace"
    wm = re.search(r'(?:open|launch|start|deploy|activate|load)\s+(?:my\s+)?(.+?)\s+workspace', cl)
    if wm:
        workspace_match = wm.group(1).strip()
    # Pattern 2: "open workspace [name]"
    if not workspace_match:
        wm = re.search(r'(?:open|launch|start|deploy|activate|load)\s+workspace\s+(.+)', cl)
        if wm:
            workspace_match = wm.group(1).strip()
    # Pattern 3: Direct workspace name references like "open gaming rig", "launch evening study"
    if not workspace_match:
        # Check if the target matches known workspace names by querying broadcast
        for cat in WORKSPACE_CATEGORIES:
            if cat in cl and ('open' in cl or 'launch' in cl or 'start' in cl or 'deploy' in cl):
                workspace_match = cat
                break
    
    if workspace_match:
        workspace_match = re.sub(r'\b(please|can you|could you|the|my|for me)\b', '', workspace_match).strip()
        if workspace_match:
            speak(f"Deploying your {workspace_match} workspace. Stand by.")
            try:
                from dashboard import broadcast_event
                broadcast_event("workspace_launch", {"name": workspace_match})
            except Exception as e:
                print(f"[Workspace] broadcast error: {e}")
            return

    # Smart home first
    if smart_home_control(cl):
        return

    # Wake-word only greetings
    if cl in ("hi", "hello", "hey", "luna"):
        set_emotion("greeting")
        speak(return_greeting())
        return

    # System Stats voice command direct handler
    if any(k in cl for k in ("system status", "system stats", "pc stats", "pc status", "show me stats", "pc state", "system state", "cpu usage and ram", "ram and cpu", "cpu and memory", "pc usage", "system usage", "pc performance", "system performance", "status batao", "pc ki sthiti", "system ki sthiti")):
        import importlib
        import pc_stats
        importlib.reload(pc_stats)
        has_hindi = any(0x0900 <= ord(char) <= 0x097F for char in c) or any(k in cl for k in ["batao", "bataao", "kya hai", "kitna", "kitni", "hai", "chal raha"])
        lang = "hi" if has_hindi else "en"
        speak(pc_stats.get_conversational_stats(lang=lang))
        return

    # Info
    if cl.startswith("what time") or "the time" in cl or cl == "time":
        tell_time()
        return
    if cl.startswith("what") and "date" in cl or cl == "date":
        tell_date()
        return
    if "weather" in cl:
        set_emotion("weather")
        # Flexible city extraction:
        # 'weather in mumbai', 'mumbai weather', 'weather of mumbai',
        # 'what is the weather in mumbai right now', 'mumbai ka weather'
        city = None
        # Try: weather in/at/for/of <city>
        m = re.search(r'weather\s+(?:in|at|for|of|ka)\s+([a-z\s]+)', cl)
        if m:
            city = m.group(1).strip()
        else:
            # Try: <city> weather
            m = re.search(r'([a-z]+)\s+(?:weather|mausam)', cl)
            if m and m.group(1) not in ('the', 'what', 'how', 'is', 'whats', 'today'):
                city = m.group(1).strip()
        # Clean trailing words like 'right now', 'today', 'now'
        if city:
            city = re.sub(r'\b(right now|today|now|please|current|currently)\b', '', city).strip()
        get_weather(city if city else None)
        return
    if "news" in cl or "headlines" in cl:
        set_emotion("news")
        topic = None
        m = re.search(r'(?:news|headlines)\s+(?:in|about|on|for|of|related to)\s+([a-z\s]+)', cl)
        if m:
            topic = m.group(1).strip()
        else:
            m = re.search(r'([a-z\s]+)\s+(?:news|headlines)', cl)
            if m and m.group(1) not in ('the', 'some', 'any', 'latest', 'today', 'give me', 'tell me'):
                topic = m.group(1).strip()
        if topic:
            topic = re.sub(r'\b(the|some|any|latest|today|please|give me|tell me|about)\b', '', topic).strip()
        get_news(topic if topic else None)
        return

    # --- YouTube channel: 'open MrBeast channel', 'open carryminati youtube channel' ---
    yt_chan = re.search(r'(?:open|go to|show)\s+(.+?)\s*(?:youtube|yt)?\s*channel', cl)
    if not yt_chan:
        yt_chan = re.search(r'(?:open|go to)\s+(.+?)\s+(?:on|in)\s+youtube', cl)
    if yt_chan:
        name = yt_chan.group(1).strip()
        name = re.sub(r'\b(the|please|can you)\b', '', name).strip()
        slug = name.replace(' ', '')
        speak(f"Opening {name} on YouTube")
        webbrowser.open(f"https://www.youtube.com/@{slug}")
        return

    # --- Site-specific search: 'search on YouTube/Amazon/Wikipedia for X' ---
    SITE_SEARCH = {
        "youtube": "https://www.youtube.com/results?search_query={q}",
        "yt":      "https://www.youtube.com/results?search_query={q}",
        "amazon":  "https://www.amazon.in/s?k={q}",
        "flipkart":"https://www.flipkart.com/search?q={q}",
        "wikipedia":"https://en.wikipedia.org/wiki/Special:Search/{q}",
        "wiki":    "https://en.wikipedia.org/wiki/Special:Search/{q}",
        "github":  "https://github.com/search?q={q}",
        "google":  "https://www.google.com/search?q={q}",
        "reddit":  "https://www.reddit.com/search/?q={q}",
        "twitter": "https://x.com/search?q={q}",
        "x":       "https://x.com/search?q={q}",
    }
    site_search_1 = re.search(r'search\s+(?:on|in)\s+(\w+)\s+(?:for\s+)?(.+)', cl)
    site_search_2 = re.search(r'search\s+(.+?)\s+(?:on|in)\s+(\w+)', cl)
    
    site = None
    query = None
    
    if site_search_1:
        site = site_search_1.group(1).strip().lower()
        query = site_search_1.group(2).strip()
    elif site_search_2:
        site = site_search_2.group(2).strip().lower()
        query = site_search_2.group(1).strip()
        
    if site and query:
        query = re.sub(r'\b(please|for me)\b', '', query).strip()
        if site in SITE_SEARCH:
            speak(f"Searching {site} for {query}")
            webbrowser.open(SITE_SEARCH[site].format(q=quote_plus(query)))
            return

    # --- Gmail compose: 'open gmail compose', 'compose email' ---
    if "compose" in cl and ("mail" in cl or "email" in cl or "gmail" in cl):
        speak("Opening Gmail compose")
        webbrowser.open("https://mail.google.com/mail/?view=cm")
        return
    if "whatsapp" in cl and ("message" in cl or "send" in cl or "compose" in cl):
        speak("Opening WhatsApp")
        webbrowser.open("https://web.whatsapp.com/")
        return
    if "google docs" in cl or "google doc" in cl:
        speak("Opening Google Docs")
        webbrowser.open("https://docs.google.com/document/create")
        return
    if "google sheets" in cl or "google sheet" in cl or "spreadsheet" in cl:
        speak("Opening Google Sheets")
        webbrowser.open("https://docs.google.com/spreadsheets/create")
        return
    if "google drive" in cl or "drive" in cl and "google" in cl:
        speak("Opening Google Drive")
        webbrowser.open("https://drive.google.com")
        return

    # --- Open (flexible: 'open gmail', 'gmail open', 'can you open gmail') ---
    # Hindi filler words to strip from targets
    FILLER = r'\b(please|can you|could you|the|for me|kar|karo|karna|do|de|na|dena|bhai|yaar|bro|khol|kholo|band|karo na)\b'
    
    target = ""
    # Try "open <target>" pattern first (e.g., "open whatsapp", "please open chrome")
    m = re.search(r'\bopen\s+(.+)', cl)
    if m:
        t = re.sub(FILLER, '', m.group(1)).strip()
        t = re.sub(r'\s+', ' ', t).strip()
        if t:
            target = t
            
    # Fallback to "<target> open" pattern (e.g., "whatsapp open", "chrome open please")
    if not target:
        m = re.search(r'(.+?)\s+open\b', cl)
        if m:
            t = re.sub(FILLER, '', m.group(1)).strip()
            t = re.sub(r'\s+', ' ', t).strip()
            if t:
                target = t
                
    if not target and cl.startswith("open "):
        target = cl[5:].strip()
        target = re.sub(FILLER, '', target).strip()
        target = re.sub(r'\s+', ' ', target).strip()
        
    if target:
        # 1) Known website?
        if target in QUICK_SITES:
            speak(f"Opening {target}")
            webbrowser.open(QUICK_SITES[target])
            return
        # 2) Partial match in QUICK_SITES
        for site_name, site_url in QUICK_SITES.items():
            if len(target) >= 3 and (site_name in target or target in site_name):
                speak(f"Opening {site_name}")
                webbrowser.open(site_url)
                return
        # 3) Try Windows app
        if open_app(target, speak):
            return
            # 4) Fallback to website ONLY if it looks like a website name
            if '.' in target or any(w in target for w in ['com', 'org', 'net', 'io', 'site', 'website']):
                open_website(target)
            else:
                speak(f"I couldn't find {target} on your system.")
            return

    if cl.startswith(("launch ", "start ", "run ")):
        target = re.sub(r"^(launch|start|run)\s+", "", cl).strip()
        target = re.sub(FILLER, '', target).strip()
        if open_app(target, speak):
            return
        if '.' in target or any(w in target for w in ['com', 'org', 'net', 'io', 'site', 'website']):
            open_website(target)
        else:
            speak(f"I couldn't find {target} on your system.")
        return



    # System Commands (Volume, Brightness, Windows, Media)
    if handle_system_command(cl, speak, music_player):
        return

    # Search (generic fallback)
    if cl.startswith(("search ", "google ", "find ")):
        q = re.sub(r"^(search|google|find)\s+(for\s+)?", "", cl).strip()
        q = re.sub(r'\b(please|for me)\b', '', q).strip()
        speak(f"Searching for {q}")
        webbrowser.open(f"https://www.google.com/search?q={quote_plus(q)}")
        return

    # Exit
    if cl in ("exit", "quit", "goodbye", "bye", "stop listening"):
        set_emotion("farewell")
        speak(random.choice(FAREWELLS))
        os._exit(0)

    # ================================================================
    # LLM INTENT DETECTION — understands ANY phrasing
    # ================================================================
    print(f"[LLM Intent] analyzing: '{cl}'")
    intent_data = detect_intent(cl)
    if intent_data:
        intent = intent_data.get("intent", "")
        params = intent_data.get("params", {})
        print(f"[LLM Intent] -> {intent} | {params}")

        if intent == "open_website":
            site = params.get("site", "").lower()
            if site in QUICK_SITES:
                speak(f"Opening {site}")
                webbrowser.open(QUICK_SITES[site])
            else:
                open_website(site)
            return

        if intent == "open_app":
            app = params.get("app", "")
            if app:
                if not open_app(app, speak):
                    # Last resort: try Windows search via powershell
                    try:
                        import subprocess
                        subprocess.Popen(["powershell", "-Command", f"Start-Process 'shell:AppsFolder' ; Start-Sleep -Milliseconds 500"], shell=True)
                    except Exception:
                        pass
                    speak(f"I couldn't find {app} on your system. Please check if it's installed.")
            return

        if intent == "open_workspace":
            ws_name = params.get("name", "")
            if ws_name:
                speak(f"Deploying your {ws_name} workspace. Stand by.")
                try:
                    from dashboard import broadcast_event
                    broadcast_event("workspace_launch", {"name": ws_name})
                except Exception as e:
                    print(f"[Workspace] broadcast error: {e}")
            return

        if intent == "play_music":
            song = params.get("song", "")
            if song:
                set_emotion("confirm")
                speak(f"Playing {song}")
                kit.playonyt(song)
            else:
                from system_control import media_play_pause
                media_play_pause()
            return

        if intent == "youtube_channel":
            name = params.get("name", "")
            if name:
                slug = name.replace(" ", "")
                speak(f"Opening {name} on YouTube")
                webbrowser.open(f"https://www.youtube.com/@{slug}")
            return



        if intent == "search_site":
            site = params.get("site", "").lower()
            query = params.get("query", "")
            SITE_URLS = {
                "youtube": "https://www.youtube.com/results?search_query={q}",
                "amazon": "https://www.amazon.in/s?k={q}",
                "flipkart": "https://www.flipkart.com/search?q={q}",
                "wikipedia": "https://en.wikipedia.org/wiki/Special:Search/{q}",
                "github": "https://github.com/search?q={q}",
                "reddit": "https://www.reddit.com/search/?q={q}",
            }
            url = SITE_URLS.get(site, "https://www.google.com/search?q={q}")
            speak(f"Searching {site} for {query}")
            webbrowser.open(url.format(q=quote_plus(query)))
            return

        if intent == "weather":
            set_emotion("weather")
            get_weather(params.get("city"))
            return

        if intent == "news":
            set_emotion("news")
            get_news(params.get("topic"))
            return

        if intent == "time":
            tell_time()
            return

        if intent == "date":
            tell_date()
            return

        if intent == "close_app":
            app = params.get("app", "")
            if app:
                if not close_app(app, speak):
                    speak(f"I don't know how to close {app}.")
            return

        if intent == "compose_email":
            speak("Opening Gmail compose")
            webbrowser.open("https://mail.google.com/mail/?view=cm")
            return

        if intent == "send_whatsapp":
            speak("Opening WhatsApp")
            webbrowser.open("https://web.whatsapp.com/")
            return

        if intent == "pc_stats":
            import importlib
            import pc_stats
            importlib.reload(pc_stats)
            has_hindi = any(0x0900 <= ord(char) <= 0x097F for char in c) or any(k in cl for k in ["batao", "bataao", "kya hai", "kitna", "kitni", "hai", "chal raha"])
            lang = "hi" if has_hindi else "en"
            ans = pc_stats.handle_pc_stats(params.get("action", "health"), lang=lang)
            speak(ans)
            return

        if intent == "clipboard":
            from clipboard_manager import handle_clipboard
            ans = handle_clipboard(params.get("action", "read"), params.get("text", ""))
            speak(ans)
            return

        if intent == "file_manager":
            from file_manager import handle_file_manager
            ans = handle_file_manager(params.get("action", ""), params.get("item_type", "file"), params.get("name", ""), params.get("location", ""))
            speak(ans)
            return

        if intent == "reminder":
            from reminder_engine import handle_reminder
            action = params.get("action", "list")
            task = params.get("task", "")
            
            time_value = params.get("time_value")
            time_unit = params.get("time_unit", "minutes")
            
            # Backwards compatibility check
            if time_value is None:
                time_value = params.get("minutes", 0)
                time_unit = "minutes"
                
            ans = handle_reminder(action, task, time_value, time_unit)
            speak(ans)
            return

        if intent == "email":
            from email_handler import handle_email
            ans = handle_email(params.get("action", "read"), params.get("to_address", ""), params.get("subject", ""), params.get("body", ""))
            speak(ans)
            return

        if intent == "advanced_whatsapp":
            from whatsapp_handler import handle_whatsapp
            ans = handle_whatsapp(params.get("contact_name", ""), params.get("message", ""))
            speak(ans)
            return

        if intent == "screenshot":
            from system_control import take_screenshot
            p = take_screenshot()
            if p:
                speak("Screenshot saved to Pictures.")
            else:
                speak("I couldn't take a screenshot.")
            return

        if intent == "write_text":
            source = params.get("source", "ai")
            content = params.get("content", "")
            
            import pyautogui
            import time
            
            # Interactive Dictation
            if source == "dictation" and (not content or content.lower().strip() in ("my own words", "my words", "what i say")):
                speak("Tell me what you want to write.")
                old_pause = recognizer.pause_threshold
                recognizer.pause_threshold = 2.0
                content = listen_for_command(timeout=10, phrase_limit=None)
                recognizer.pause_threshold = old_pause
                
                if not content:
                    speak("I didn't hear anything to write.")
                    return
            elif not content:
                speak("I don't know what to write.")
                return
                
            if source == "ai":
                speak("Generating text...")
                try:
                    response = groq_client.chat.completions.create(
                        model=GROQ_MODEL,
                        messages=[
                            {"role": "system", "content": "You are a helpful AI assistant. Generate ONLY the requested text. No markdown formatting, no pleasantries, no asterisks. Just the raw text. If the user asks a question, answer it directly in plain text. If the user asks for an 'application', format it strictly as a formal application (e.g., 'To, The Principal/Manager', 'Subject:', 'Respected Sir/Madam'), NOT as a standard letter ('Dear...')."},
                            {"role": "user", "content": f"Please generate a complete, well-written draft or answer for the following request: {content}\n\nIf the request is short (like just 'application' or 'poem'), invent a relevant and complete example (e.g., a formal 2-day sick leave application)."}
                        ],
                        temperature=0.7,
                        max_tokens=500,
                        user="luna_user"
                    )
                    choice_msg = response.choices[0].message
                    if getattr(choice_msg, "refusal", None):
                        raise Exception("Content generation refused by model")
                    text_to_type = choice_msg.content.strip()
                except Exception as e:
                    print(f"[AI Write] error: {e}")
                    speak("I couldn't generate the text.")
                    return
            else:
                text_to_type = content
                
            speak("Ready. Please click on the text box.")
            time.sleep(3)  # Give user 3 seconds to focus the correct text field
            
            # Write via clipboard to prevent skipped characters
            try:
                import pyperclip
                original_clipboard = pyperclip.paste()
                pyperclip.copy(text_to_type)
                pyautogui.hotkey('ctrl', 'v')
                time.sleep(0.1)
                if original_clipboard is not None:
                    pyperclip.copy(original_clipboard)
            except Exception as e:
                print(f"[Write text paste fallback] error: {e}")
                pyautogui.write(text_to_type, interval=0.01)
            speak("Done.")
            return

        if intent == "vision_type":
            instruction = params.get("instruction", "Describe what is on the screen.")
            speak("Analyzing the screen to write that for you...")
            
            from system_control import take_screenshot
            import tempfile
            import base64
            
            try:
                temp_path = os.path.join(tempfile.gettempdir(), "luna_vision_type.png")
                screenshot_path = take_screenshot(temp_path)
                
                if screenshot_path and os.path.exists(screenshot_path):
                    with open(screenshot_path, "rb") as image_file:
                        base64_image = base64.b64encode(image_file.read()).decode('utf-8')
                        
                    response = groq_client.chat.completions.create(
                        model=GROQ_VISION_MODEL,
                        messages=[
                            {"role": "system", "content": "You are a helpful AI assistant. Look at the user's screen image. Follow their instruction exactly to generate text. Return ONLY the raw text that should be typed out. No conversational filler, no markdown formatting, no backticks, no introductory phrases. Just the exact text to type."},
                            {"role": "user", "content": [{"type": "text", "text": instruction}, {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}]}
                        ],
                        temperature=0.4,
                        max_tokens=500
                    )
                    text_to_type = response.choices[0].message.content.strip()
                    
                    try:
                        os.remove(screenshot_path)
                    except:
                        pass
                        
                    if text_to_type:
                        speak("Ready to type. Please click inside the text box now.")
                        import time
                        import pyautogui
                        time.sleep(3)
                        # Write via clipboard to prevent skipped characters
                        try:
                            import pyperclip
                            original_clipboard = pyperclip.paste()
                            pyperclip.copy(text_to_type)
                            pyautogui.hotkey('ctrl', 'v')
                            time.sleep(0.1)
                            if original_clipboard is not None:
                                pyperclip.copy(original_clipboard)
                        except Exception as e:
                            print(f"[Vision Type paste fallback] error: {e}")
                            pyautogui.write(text_to_type, interval=0.01)
                        speak("Done.")
                    else:
                        speak("I couldn't generate anything to type.")
                else:
                    speak("I couldn't capture the screen.")
            except Exception as e:
                print(f"[Vision Type] error: {e}")
                speak("I encountered an error trying to process the screen.")
            return

        if intent == "vision":
            question = params.get("question", "What is on my screen?")
            speak("Taking a look...")
            
            from system_control import take_screenshot
            import tempfile
            import base64
            
            try:
                # Use a temp file for the screenshot
                temp_path = os.path.join(tempfile.gettempdir(), "luna_vision.png")
                screenshot_path = take_screenshot(temp_path)
                
                if screenshot_path and os.path.exists(screenshot_path):
                    with open(screenshot_path, "rb") as image_file:
                        base64_image = base64.b64encode(image_file.read()).decode('utf-8')
                        
                    # Stream the vision model's response
                    set_emotion("chat")
                    speak_stream(groq_vision_stream(question, base64_image))
                    
                    # Cleanup
                    try:
                        os.remove(screenshot_path)
                    except Exception:
                        pass
                else:
                    speak("I couldn't capture the screen.")
            except Exception as e:
                print(f"[Vision] error: {e}")
                speak("I couldn't process the screen right now.")
            return

        if intent == "automate":
            task = params.get("task", "")
            if not task:
                speak("What task would you like me to automate?")
                return
            
            speak("Writing an automation script for that...")
            from automation_agent import generate_script, execute_script
            code = generate_script(task)
            
            if not code:
                speak("I encountered an error while writing the script.")
                return
                
            speak("I have written the script. Do you want me to execute it?")
            ans = None
            if source == "text":
                # Broadcast chat_done so the frontend unblocks the input text area
                try:
                    from dashboard import broadcast_event
                    broadcast_event("chat_done", {})
                except Exception:
                    pass
                
                import dashboard
                import queue
                dashboard.PENDING_RESPONSE_QUEUE = queue.Queue()
                try:
                    # Wait for user input from Chat UI for up to 20 seconds
                    ans = dashboard.PENDING_RESPONSE_QUEUE.get(timeout=20)
                except queue.Empty:
                    ans = None
                finally:
                    dashboard.PENDING_RESPONSE_QUEUE = None
            else:
                ans = listen_for_command(timeout=8)

            if ans and ("yes" in ans.lower() or "run" in ans.lower() or "do it" in ans.lower() or "yeah" in ans.lower() or "ok" in ans.lower() or "sure" in ans.lower()):
                speak("Executing the script now. You can say 'Stop' at any time to cancel it.")
                result = execute_script(code, stop_task)
                speak(result)

            else:
                speak("Okay, I have cancelled the execution.")
            return

        if intent == "remember":
            fact = params.get("fact", "")
            if fact:
                from memory_manager import save_fact
                save_fact(fact)
                speak("Got it, I'll remember that.")
            else:
                speak("I didn't quite catch what you wanted me to remember.")
            return

        if intent == "system":
            action = params.get("action", "")
            if action in ("shutdown", "shut down"):
                shutdown_pc()
                return
            if action in ("restart", "reboot"):
                restart_pc()
                return
            if action == "lock":
                lock_pc()
                return

        if intent == "volume":
            from system_control import set_volume, change_volume, get_volume, mute_toggle
            action = params.get("action", "")
            val = params.get("value")
            if val is not None:
                try:
                    val = int(val)
                except Exception:
                    val = None
            
            if action == "increase":
                change_volume(val if val else 10)
                speak(f"Volume {get_volume()} percent.")
            elif action == "decrease":
                change_volume(-(val if val else 10))
                speak(f"Volume {get_volume()} percent.")
            elif action == "set" and val is not None:
                set_volume(val)
                speak(f"Volume set to {val} percent.")
            elif action == "mute":
                mute_toggle()
                speak("Muted.")
            elif action == "unmute":
                mute_toggle()
                speak("Unmuted.")
            elif action == "max":
                set_volume(100)
                speak("Volume maxed out.")
            elif action == "min":
                set_volume(0)
                speak("Volume at zero.")
            return

        if intent == "brightness":
            from system_control import set_brightness, change_brightness, get_brightness
            action = params.get("action", "")
            val = params.get("value")
            if val is not None:
                try:
                    val = int(val)
                except Exception:
                    val = None
            
            if action == "increase":
                change_brightness(val if val else 15)
                speak(f"Brightness {get_brightness()} percent.")
            elif action == "decrease":
                change_brightness(-(val if val else 15))
                speak(f"Brightness {get_brightness()} percent.")
            elif action == "set" and val is not None:
                set_brightness(val)
                speak(f"Brightness at {val} percent.")
            elif action == "max":
                set_brightness(100)
                speak("Brightness at max.")
            elif action == "min":
                set_brightness(0)
                speak("Brightness at zero.")
            return

        if intent == "media":
            from system_control import media_play_pause, media_next, media_prev
            action = params.get("action", "")
            if action in ("play", "pause"):
                media_play_pause()
            elif action == "next":
                media_next()
                speak("Next track.")
            elif action == "prev":
                media_prev()
                speak("Previous track.")
            return

        if intent == "window":
            from system_control import focus_window, minimize_active, maximize_active, close_active, minimize_all
            action = params.get("action", "")
            app = params.get("app", "")
            if action == "focus" and app: 
                if focus_window(app):
                    speak(f"Switched to {app}.")
                else:
                    try:
                        if open_app(app, speak):
                            return
                    except Exception:
                        pass
                    speak(f"I couldn't find {app} open.")
            elif action == "minimize":
                minimize_active()
            elif action == "maximize":
                maximize_active()
            elif action == "close":
                close_active()
            elif action == "minimize_all":
                minimize_all()
                speak("Showing desktop.")
            return

        if intent == "greeting":
            set_emotion("greeting")
            speak(return_greeting())
            return

        if intent == "farewell":
            set_emotion("farewell")
            speak(random.choice(FAREWELLS))
            os._exit(0)

        # intent == "conversation" or unknown → talk to Groq
    
    # Default → stream Groq (Llama 3.3) → stream TTS
    set_emotion("default")
    speak_stream(groq_stream(c))


# ================================================================
# LLM INTENT DETECTION ENGINE
# ================================================================
INTENT_PROMPT = """You are a command parser for a voice assistant. Given the user's command, return ONLY valid JSON.

Available intents:
- open_website: params {site} — e.g. "gmail", "youtube", "whatsapp"  
- open_app: params {app} — e.g. "photoshop", "notepad", "chrome"
- play_music: params {song} — song/artist name
- youtube_channel: params {name} — channel name
- search: params {query} — general search
- search_site: params {site, query} — search on specific site
- weather: params {city} — optional city name
- news: params {topic} — get news headlines. topic is optional (e.g. "MP", "Delhi", "technology")
- time: params {} — current time
- date: params {} — current date
- close_app: params {app} — close an application
- compose_email: params {} — compose new email
- send_whatsapp: params {} — open whatsapp web
- email: params {action, to_address, subject, body} — action: 'send', 'read'. to_address: recipient email address. subject: email subject. body: email message.
- advanced_whatsapp: params {contact_name, message} — contact_name: name of the person. message: message to send.
- screenshot: params {} — take screenshot
- pc_stats: params {action} — action: 'cpu', 'ram', 'battery', 'disk', 'processes', 'health'
- clipboard: params {action, text} — action: 'read', 'write', 'clear'. text: (optional) text to copy
- file_manager: params {action, item_type, name, location} — action: 'create', 'delete', 'list'. item_type: 'file', 'folder'. name: name of file/folder. location: 'desktop', 'documents', 'downloads'
- reminder: params {action, task, time_value, time_unit} — action: 'add', 'cancel', 'list'. task: description. time_value: number representing time duration. time_unit: string representing duration unit ('seconds', 'minutes', 'hours') — default is 'minutes'.
- write_text: params {source, content} — source: 'ai' (generate content or answer question 'content') or 'dictation' (type exactly the words, ONLY if user says 'my own words'). content: topic or exact text.
- system: params {action} — shutdown/restart/lock
- volume: params {action, value} — action: 'set', 'increase', 'decrease', 'mute', 'unmute', 'max', 'min'. value: number (0-100, optional)
- brightness: params {action, value} — action: 'set', 'increase', 'decrease', 'max', 'min'. value: number (0-100, optional)
- media: params {action} — action: 'play', 'pause', 'next', 'prev'
- window: params {action, app} — action: 'focus', 'minimize', 'maximize', 'close', 'minimize_all'. app: name of the app (optional)
- vision: params {question} — user asks a question about what is on their screen or asks to read the screen
- vision_type: params {instruction} — user tells you to look at the screen and type something based on what you see (e.g., "look at my screen and write a compliment", "write a review of this code")
- greeting: params {} — user is just saying hello
- automate: params {task} — user asks you to automate a PC task (e.g., "organize my downloads folder", "rename images")
- remember: params {fact} — user tells you to remember something specific (e.g. "remember my favorite color is blue")
- open_workspace: params {name} — user wants to open/launch/deploy/start a workspace (e.g. "open my coding workspace", "launch gaming rig", "start study workspace", "deploy office workspace")
- farewell: params {} — user is saying goodbye
- conversation: params {} — general question/chat (not a command)

CRITICAL: If user says ANYTHING about "workspace" (e.g. open workspace, launch workspace, deploy workspace, start workspace), ALWAYS use intent "open_workspace".

Examples:
"yo open that beast guy's channel" → {"intent":"youtube_channel","params":{"name":"MrBeast"}}
"bro can you open photoshop please" → {"intent":"open_app","params":{"app":"photoshop"}}
"open coding workspace" → {"intent":"open_workspace","params":{"name":"coding"}}
"launch my gaming rig" → {"intent":"open_workspace","params":{"name":"gaming rig"}}
"deploy the study workspace" → {"intent":"open_workspace","params":{"name":"study"}}
"start office workspace" → {"intent":"open_workspace","params":{"name":"office"}}
"open workspace for video editing" → {"intent":"open_workspace","params":{"name":"video editing"}}
"search best laptops on amazon" → {"intent":"search_site","params":{"site":"amazon","query":"best laptops"}}
"play that shape of you song bro" → {"intent":"play_music","params":{"song":"shape of you"}}
"what's the weather like in mumbai" → {"intent":"weather","params":{"city":"mumbai"}}
"who invented the internet" → {"intent":"conversation","params":{}}
"close chrome" → {"intent":"close_app","params":{"app":"chrome"}}
"compose a new email" → {"intent":"compose_email","params":{}}
"send a whatsapp message" → {"intent":"send_whatsapp","params":{}}
"write an application for leave" → {"intent":"write_text","params":{"source":"ai","content":"application for leave"}}
"right an application" → {"intent":"write_text","params":{"source":"ai","content":"an application"}}
"write a poem about the moon" → {"intent":"write_text","params":{"source":"ai","content":"a poem about the moon"}}
"write hello my name is john" → {"intent":"write_text","params":{"source":"dictation","content":"hello my name is john"}}
"what is open on my screen" → {"intent":"vision","params":{"question":"what is open on my screen"}}
"remember that my name is alex" → {"intent":"remember","params":{"fact":"my name is alex"}}
"remind me to sleep in 5 seconds" → {"intent":"reminder","params":{"action":"add","task":"sleep","time_value":5,"time_unit":"seconds"}}
"luna 2 minutes ka timer lagao" → {"intent":"reminder","params":{"action":"add","task":"timer","time_value":2,"time_unit":"minutes"}}
"organize my desktop" → {"intent":"automate","params":{"task":"organize my desktop"}}
"look at my screen and write a compliment" → {"intent":"vision_type","params":{"instruction":"write a compliment based on what is on the screen"}}

Return ONLY the JSON object. No explanation, no markdown."""

def detect_intent(command: str) -> dict | None:
    """Use Groq LLM to classify user intent — understands ANY phrasing."""
    try:
        response = groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": INTENT_PROMPT},
                {"role": "user", "content": command},
            ],
            temperature=0.1,   # low temp = more deterministic
            max_tokens=100,
            stream=False,      # we need complete JSON
        )
        text = response.choices[0].message.content.strip()
        # Clean any markdown wrapping
        text = text.replace("```json", "").replace("```", "").strip()
        result = json.loads(text)
        return result
    except json.JSONDecodeError:
        print(f"[LLM Intent] bad JSON: {text}")
        return None
    except Exception as e:
        print(f"[LLM Intent] error: {e}")
        return None

# ================================================================
# 7)  RING BUFFER WAKE SYSTEM — captures "Luna play music" in one breath
# ================================================================
from collections import deque

QUICK_ACTIONS = ["pause", "resume", "stop", "stopped", "next", "skip",
                 "louder", "quieter", "quiet", "cancel",
                 "chup", "bas", "ruk", "ruko", "band"]

# Ring buffer: ~30 seconds at 16kHz (longer = captures full sentences better)
RING_BUFFER_BLOCKS = 500

def clean_and_normalize_audio(raw_bytes: bytes) -> bytes:
    """Normalize PCM 16-bit audio volume safely without clipping distortion."""
    if not raw_bytes:
        return raw_bytes
    try:
        audio_data = np.frombuffer(raw_bytes, dtype=np.int16).astype(np.float32)
        peak = np.max(np.abs(audio_data))
        if peak > 28000.0:
            gain = 25000.0 / peak
            audio_data = audio_data * gain
        elif 500.0 < peak < 12000.0:
            gain = min(2.5, 22000.0 / peak)
            audio_data = audio_data * gain
            audio_data = np.clip(audio_data, -32768, 32767)
        return audio_data.astype(np.int16).tobytes()
    except Exception as e:
        print("[Audio Normalization] Error:", e)
        return raw_bytes

class WakeListener:
    def __init__(self, model_path=VOSK_MODEL_PATH):
        if not os.path.isdir(model_path):
            raise FileNotFoundError(
                f"Vosk model not found at '{model_path}'. "
                "Download small English model from https://alphacephei.com/vosk/models")
        self.model = Model(model_path)
        # Restricted grammar for fast, noise-robust wake word detection with one-breath command capability
        prefixes = ["open", "close", "launch", "start", "run", "play", "search", 
                    "what", "whats", "how", "show", "switch", "turn", "set", 
                    "write", "make", "find", "get", "please", "can", "could"]
        
        # List of common apps, websites, targets, and filler words to prevent Vosk search graph collapse on out-of-vocabulary terms
        common_apps = [
            "youtube", "photoshop", "word", "excel", "powerpoint", "chrome", "firefox", "brave", "edge", 
            "vscode", "code", "spotify", "discord", "whatsapp", "telegram", "slack", "vlc", "steam", 
            "calculator", "notepad", "paint", "explorer", "settings", "cmd", "terminal", "zoom", "figma", 
            "obs", "facebook", "instagram", "gmail", "google", "drive", "github"
        ]
        common_targets = [
            "music", "song", "video", "mute", "unmute", "volume", "brightness", "light", "fan", "smart", 
            "home", "time", "date", "day", "weather", "news", "joke", "stats", "pc", "system", "file", 
            "folder", "window", "tab", "screen"
        ]
        filler_words = [
            "please", "the", "a", "an", "and", "to", "me", "my", "for", "on", "in", "of", "up", "down", 
            "off", "karo", "kholo", "chalao", "band", "ruk", "ruko", "sun", "suno", "yar", "yara", "bhai"
        ]

        vocab_words = []
        for w in WAKE_WORDS + QUICK_ACTIONS + prefixes + common_apps + common_targets + filler_words:
            vocab_words.extend(w.split())
        vocab = list(set(vocab_words)) + ["[unk]"]
        self.rec = KaldiRecognizer(self.model, SAMPLE_RATE, json.dumps(vocab))
        # Open vocabulary recognizer for real-time command streaming
        self.cmd_rec = KaldiRecognizer(self.model, SAMPLE_RATE)
        self.q = queue.Queue()
        self.ring_buffer = deque(maxlen=RING_BUFFER_BLOCKS)
        self.interrupted_with_wake = False
        
        # Start a single persistent RawInputStream for the lifecycle of the assistant (1024 blocksize = 64ms latency)
        self.stream = sd.RawInputStream(samplerate=SAMPLE_RATE, blocksize=1024,
                                        dtype="int16", channels=1, callback=self._cb)
        self.stream.start()

    def stop_stream(self):
        """Safely stop and close the persistent stream to release the mic."""
        try:
            self.stream.stop()
            self.stream.close()
        except Exception:
            pass

    def start_stream(self):
        """Safely recreate and start the persistent stream."""
        try:
            self.stop_stream()
        except Exception:
            pass
        try:
            self.stream = sd.RawInputStream(samplerate=SAMPLE_RATE, blocksize=1024,
                                            dtype="int16", channels=1, callback=self._cb)
            self.stream.start()
        except Exception as e:
            print("[WakeListener] Error restarting stream:", e)

    def _cb(self, indata, frames, t, status):
        try:
            raw = bytes(indata)
            self.q.put(raw)
            self.ring_buffer.append(raw)  # store in ring buffer
            
            # Calculate RMS for visual widget if we are not busy/speaking
            if not is_speaking.is_set() and not is_busy.is_set():
                arr = np.frombuffer(raw, dtype=np.int16)
                rms = np.sqrt(np.mean(arr.astype(np.float32)**2))
                send_widget_state("listening", float(rms))
        except Exception:
            pass

    def _get_buffered_audio(self):
        """Join ring buffer into a single AudioData for STT."""
        raw_bytes = b"".join(self.ring_buffer)
        return sr.AudioData(raw_bytes, SAMPLE_RATE, 2)  # 2 = sample_width (int16)

    def wait_for_wake(self):
        """
        Continuous dynamic voice listener.
        Captures all speech via VAD and STT.
        Only executes if the keyword 'Luna' is spoken.
        """
        if self.interrupted_with_wake:
            self.interrupted_with_wake = False
            return (None, "listen")

        # Drain audio queue and clear ring buffer
        while not self.q.empty():
            try:
                self.q.get_nowait()
            except queue.Empty:
                break
        self.ring_buffer.clear()

        recorded_blocks = []
        speech_started = False
        silence_blocks = 0
        max_silence_blocks = 24  # ~1.5s post-speech silence cutoff — gives user time to speak full thoughts comfortably
        max_total_blocks = 240   # 15s max recording duration

        engine = _get_luna_stt_engine()
        try:
            if engine and engine.vad_model:
                engine.vad_model.reset_states()
        except Exception:
            pass

        while True:
            # Check text queue unconditionally for web UI commands
            from dashboard import TEXT_COMMAND_QUEUE
            try:
                text_cmd = TEXT_COMMAND_QUEUE.get_nowait()
                return (text_cmd, "text")
            except queue.Empty:
                pass

            if is_speaking.is_set():
                time.sleep(0.1)
                continue

            try:
                data = self.q.get(timeout=0.2)
            except queue.Empty:
                continue

            recorded_blocks.append(data)
            audio_float = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0

            is_user_speaking = False
            if HAS_TORCH and engine and engine.vad_model:
                with torch.no_grad():
                    for offset in [0, 512]:
                        chunk = audio_float[offset:offset+512]
                        if len(chunk) == 512:
                            tensor_audio = torch.from_numpy(chunk).unsqueeze(0)
                            try:
                                speech_prob = engine.vad_model(tensor_audio, SAMPLE_RATE).item()
                            except Exception:
                                speech_prob = 0.0
                            if speech_prob > 0.30:
                                is_user_speaking = True
                                break
            else:
                rms = np.sqrt(np.mean(audio_float**2))
                if rms > 0.015:
                    is_user_speaking = True

            if is_user_speaking:
                if not speech_started:
                    speech_started = True
                silence_blocks = 0
                rms_val = float(np.sqrt(np.mean(audio_float**2)) * 10000.0)
                send_widget_state("listening", rms_val)
            else:
                if speech_started:
                    silence_blocks += 1

            if speech_started and silence_blocks >= max_silence_blocks:
                break

            if len(recorded_blocks) >= max_total_blocks:
                break

        if not speech_started or not recorded_blocks:
            send_widget_state("idle")
            return (None, None)

        # Process full recorded audio utterance
        send_widget_state("thinking")
        try:
            raw_bytes = b"".join(recorded_blocks)
            audio_data = sr.AudioData(raw_bytes, SAMPLE_RATE, 2)
            
            full_text = transcribe_audio_google_with_whisper_fallback(audio_data)
            if full_text:
                full_text_clean = full_text.strip()
                # Un-concatenate fast-speech tokens (e.g., 'lunaset' -> 'luna set', 'lunaopen' -> 'luna open')
                full_text_clean = re.sub(r'\b(luna|lunar|loona|loonar|lena|lana|lola|linear|ruler|lunas)([a-z]+)\b', r'\1 \2', full_text_clean, flags=re.IGNORECASE)
                full_text_clean = re.sub(r'\b([a-z]+)(luna|lunar|loona|loonar|lena|lana|lola|linear|ruler|lunas)\b', r'\1 \2', full_text_clean, flags=re.IGNORECASE)
                full_text_lower = full_text_clean.lower()

                luna_regex = r'\b(luna|lunar|loona|loonar|lena|lana|lola|linear|ruler|lunas)\b'

                # Keyword Gating Rule: Speech MUST contain "Luna" (or phonetic variants)
                if not re.search(luna_regex, full_text_lower):
                    print(f"[STT Ignored - No 'Luna' keyword]: '{full_text_clean}'")
                    return (None, None)

                # Check if it's a simple call/greeting (e.g. "hello luna", "okay luna", "luna")
                clean_remainder = re.sub(r'\b(luna|lunar|loona|loonar|lena|lana|lola|linear|ruler|lunas|hey|hello|hi|ok|okay)\b', '', full_text_clean, flags=re.IGNORECASE)
                clean_remainder = re.sub(r'\s+', ' ', clean_remainder).strip('.,!?;:"\'- ')

                if len(clean_remainder) <= 1:
                    print(f"[Greeting Detected]: '{full_text_clean}'")
                    return ("__GREETING_PROMPT__", "ring")
                else:
                    # Direct command with "Luna" included — strip keyword and execute!
                    cmd_cleaned = re.sub(luna_regex, '', full_text_clean, flags=re.IGNORECASE)
                    cmd_cleaned = re.sub(r'\s+', ' ', cmd_cleaned).strip('.,!?;:"\'- ')
                    print(f"[Luna Command Detected]: '{cmd_cleaned}' (Full speech: '{full_text_clean}')")
                    return (cmd_cleaned, "ring")
        except Exception as e:
            safe_print(f"[Speech STT] error: {e}")

        return (None, None)

# ================================================================
# 8)  FALLBACK COMMAND CAPTURE (Google STT — when only "Luna" is heard)
# ================================================================
recognizer = sr.Recognizer()
recognizer.energy_threshold = 150      # stable low-noise floor sensitivity
recognizer.dynamic_energy_threshold = False
recognizer.pause_threshold = 0.8       # wait 0.8s of silence = user done talking
recognizer.non_speaking_duration = 0.5 # min silence to consider phrase boundary
recognizer.operation_timeout = None    # no timeout on recognition itself

def transcribe_audio_google_with_whisper_fallback(audio_data) -> str | None:
    """Transcribes audio dynamically prioritizing the user-selected STT_ENGINE:
    - google: Google Web Speech (Free Online) -> Groq Cloud -> Local Whisper
    - groq: Groq Cloud Whisper API -> Google Web Speech -> Local Whisper
    - whisper_local: Local Faster Whisper -> Groq Cloud -> Google Web Speech
    """
    
    def try_whisper_local():
        try:
            engine = _get_luna_stt_engine()
            if not engine or not engine.model:
                return None

            pcm_bytes = audio_data.get_raw_data()
            raw_pcm_int16 = np.frombuffer(pcm_bytes, dtype=np.int16)
            
            # Save debug.wav before transcription
            import wave
            try:
                with wave.open("debug.wav", 'wb') as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(16000)
                    wf.writeframes(raw_pcm_int16.tobytes())
            except Exception:
                pass

            audio_np = raw_pcm_int16.astype(np.float32) / 32768.0
            if len(audio_np) > 0:
                audio_np = audio_np - np.mean(audio_np)
                peak = np.max(np.abs(audio_np))
                if peak > 0.001:
                    audio_np = (audio_np / peak) * 0.95

            start_time = time.time()
            segments, info = engine.model.transcribe(
                audio_np,
                language="en",
                beam_size=5,
                best_of=5,
                temperature=0.0,
                vad_filter=True,
                initial_prompt="Luna, okay Luna, hey Luna, open, close, set",
                condition_on_previous_text=False
            )

            text = " ".join(seg.text for seg in segments).strip()
            stt_latency = time.time() - start_time
            
            hallucinations = [
                "thank you", "thanks for watching", "subtitles by", "amara.org",
                "subscribe", "like and subscribe", "you", "the", "bye", "[music]",
                "[applause]", "[laughter]", "[silence]"
            ]
            clean_text_lower = text.lower().strip('.!?, ')
            if clean_text_lower in hallucinations or len(clean_text_lower) <= 1:
                return None
            
            if text and len(text) > 1:
                safe_print(f"[STT Whisper Local] '{text}' | Latency: {stt_latency:.2f}s | Saved: debug.wav")
                return text
        except Exception as e:
            safe_print(f"[STT Whisper Local] failed: {e}")
        return None

    def try_groq():
        if GROQ_API_KEY and groq_client:
            try:
                import io
                wav_data = audio_data.get_wav_data()
                audio_file = io.BytesIO(wav_data)
                audio_file.name = "speech.wav"
                start_time = time.time()
                transcription = groq_client.audio.transcriptions.create(
                    file=audio_file,
                    model="whisper-large-v3",
                    prompt=(
                        "Luna AI assistant. Bilingual Hindi-English. "
                        "Luna, hey Luna, okay Luna. "
                        "YouTube, Chrome, WhatsApp, Gmail, Notepad, Excel, Word. "
                        "open, close, play, search, write, weather, news, volume, brightness."
                    ),
                    temperature=0.0
                )
                text = transcription.text.lower().strip()
                if text and len(text) > 1:
                    safe_print(f"[STT Groq Cloud] '{text}' ({time.time() - start_time:.2f}s)")
                    return text
            except Exception as e:
                safe_print(f"[STT Groq Cloud] failed: {e}")
        return None

    def try_google():
        try:
            start_time = time.time()
            text = recognizer.recognize_google(audio_data, language=STT_LANGUAGE).lower().strip()
            if text and len(text) > 1:
                safe_print(f"[STT Google Free] '{text}' ({time.time() - start_time:.2f}s)")
                return text
        except Exception as e:
            safe_print(f"[STT Google Free] failed: {e}")
        return None

    def try_elevenlabs():
        if ELEVENLABS_API_KEY:
            try:
                import io
                wav_data = audio_data.get_wav_data()
                audio_file = io.BytesIO(wav_data)
                audio_file.name = "speech.wav"
                
                start_time = time.time()
                url = "https://api.elevenlabs.io/v1/speech-to-text"
                headers = {
                    "xi-api-key": ELEVENLABS_API_KEY
                }
                files = {
                    "file": ("speech.wav", audio_file, "audio/wav")
                }
                data = {
                    "model_id": "scribe_v2"
                }
                response = requests.post(url, headers=headers, files=files, data=data, timeout=15)
                if response.status_code == 200:
                    text = response.json().get("text", "").lower().strip()
                    if text and len(text) > 1:
                        safe_print(f"[STT ElevenLabs] '{text}' ({time.time() - start_time:.2f}s)")
                        return text
                else:
                    safe_print(f"[STT ElevenLabs] failed with code {response.status_code}: {response.text}")
            except Exception as e:
                safe_print(f"[STT ElevenLabs] failed: {e}")
        return None

    # Determine execution sequence based on STT_ENGINE
    if STT_ENGINE == "google":
        sequence = [try_google, try_groq, try_elevenlabs, try_whisper_local]
    elif STT_ENGINE == "groq":
        sequence = [try_groq, try_google, try_elevenlabs, try_whisper_local]
    elif STT_ENGINE == "elevenlabs":
        sequence = [try_elevenlabs, try_groq, try_google, try_whisper_local]
    else:  # "whisper_local"
        sequence = [try_whisper_local, try_groq, try_elevenlabs, try_google]

    for attempt in sequence:
        res = attempt()
        if res:
            return res

    return None

def listen_for_command(timeout=10, phrase_limit=None) -> str | None:
    """Listen after wake word using the active WakeListener stream (no close/reopen)."""
    global wake_listener_instance
    if not wake_listener_instance:
        return None
        
    wl = wake_listener_instance
    
    # Reset command recognizer and clear ring buffer for new command
    wl.ring_buffer.clear()
    wl.cmd_rec.Reset()
    
    # Drain stale audio from queue — blocks that accumulated while Luna was
    # speaking her prompt contain her own voice and must be discarded
    while not wl.q.empty():
        try:
            wl.q.get_nowait()
        except queue.Empty:
            break
    
    bg_rms = 250.0
    recorded_blocks = []
    speech_started = False
    speech_start_index = 0
    silence_blocks = 0
    
    # Calculate max blocks based on timeout parameter (64ms per block)
    max_total_blocks = int(timeout / 0.064)
    
    print("[Listening to command...]")
    send_widget_state("listening")
    
    engine = _get_luna_stt_engine()
    try:
        engine.vad_model.reset_states()
    except Exception:
        pass
    
    for i in range(max_total_blocks):
        try:
            data = wl.q.get(timeout=0.5)
        except queue.Empty:
            break
            
        recorded_blocks.append(data)
        
        # Use Silero VAD for highly robust real-time speech detection
        # Silero VAD v5+ strictly requires input chunk sizes of exactly 512 samples.
        # Since our block size is 1024, we check both 512-sample sub-chunks.
        audio_float = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
        is_user_speaking = False
        if HAS_TORCH and engine and engine.vad_model:
            with torch.no_grad():
                for offset in [0, 512]:
                    chunk = audio_float[offset:offset+512]
                    if len(chunk) == 512:
                        tensor_audio = torch.from_numpy(chunk).unsqueeze(0)
                        try:
                            speech_prob = engine.vad_model(tensor_audio, SAMPLE_RATE).item()
                        except Exception:
                            speech_prob = 0.0
                        if speech_prob > 0.30:
                            is_user_speaking = True
                            break
        else:
            rms = np.sqrt(np.mean(audio_float**2))
            if rms > 0.015:
                is_user_speaking = True
        
        if is_user_speaking:
            if not speech_started:
                speech_started = True
                speech_start_index = len(recorded_blocks) - 1
            silence_blocks = 0
        else:
            silence_blocks += 1
  
        # Feed to open vocabulary recognizer for streaming transcription feedback
        if speech_started:
            wl.cmd_rec.AcceptWaveform(data)
            partial_json = wl.cmd_rec.PartialResult()
            try:
                partial_txt = json.loads(partial_json).get("partial", "").strip()
                if partial_txt:
                    from dashboard import broadcast_event
                    broadcast_event("stt_partial", {"text": partial_txt})
            except Exception:
                pass
            
        # Check stop conditions
        if speech_started:
            if silence_blocks >= 28:  # 28 blocks @ 64ms = 1.8s of silence — tolerates natural pauses in speech
                break
        else:
            if silence_blocks >= 70:  # 4.5 seconds of silence at start (70 blocks @ 64ms) = timeout
                print("[Listen] No speech started (timeout).")
                return None
                
    if not speech_started or not recorded_blocks:
        print("[Listen] No speech started or no audio captured.")
        return None

    # Slice the recorded blocks from 500ms (8 blocks @ 64ms) before speech started to discard leading silence
    start_idx = max(0, speech_start_index - 8)
    final_blocks = recorded_blocks[start_idx:]
    
    if not final_blocks:
        print("[Listen] No audio blocks captured (final_blocks is empty).")
        return None
        
    wl.ring_buffer.clear()
    for b in final_blocks:
        wl.ring_buffer.append(b)
        
    print(f"[Listen] Finished capturing command. Total blocks: {len(final_blocks)}")
    send_widget_state("thinking")
    
    # Transcribe using Google STT with Whisper fallback
    try:
        audio_data = wl._get_buffered_audio()
        final_text = transcribe_audio_google_with_whisper_fallback(audio_data)
        if final_text:
            from dashboard import broadcast_event
            broadcast_event("stt_final", {"text": final_text})
        return final_text
    except Exception as e:
        safe_print(f"[STT Error] {e}")
        return None

# ================================================================
# 9)  MAIN LOOP
# ================================================================
def barge_in_listener(wake_listener=None):
    """Listen for interrupt commands during speech using Vosk.
    Runs in a separate thread while process_command executes.
    Sets stop_speaking event when 'stop', 'luna stop', 'quiet', etc. are heard."""
    import sounddevice as sd
    
    INTERRUPT_WORDS = {"stop", "stopped", "quiet", "cancel", "shut up", "pause",
                       "chup", "bas", "ruk", "ruko", "band karo"}
    
    try:
        model_path = VOSK_MODEL_PATH
        if not os.path.isdir(model_path):
            return  # No model, can't listen
        
        model = Model(model_path)
        # Split multi-word strings into single words for Vosk grammar compatibility
        vocab_words = []
        for w in list(WAKE_WORDS) + list(INTERRUPT_WORDS):
            vocab_words.extend(w.split())
        vocab = list(set(vocab_words)) + ["[unk]"]
        rec = KaldiRecognizer(model, SAMPLE_RATE, json.dumps(vocab))
        
        if wake_listener:
            # Drain the shared queue first to avoid processing stale data
            while not wake_listener.q.empty():
                try:
                    wake_listener.q.get_nowait()
                except queue.Empty:
                    break
                    
            has_started_speaking = False
            while not stop_task.is_set():
                if stop_speaking.is_set():
                    break  # Already interrupted, exit
                
                # Exit if the assistant is no longer speaking AND not busy
                if not is_speaking.is_set() and not is_busy.is_set():
                    break
                
                try:
                    data = wake_listener.q.get(timeout=0.1)
                except queue.Empty:
                    continue
                
                if is_speaking.is_set():
                    has_started_speaking = True
                
                if has_started_speaking and not is_speaking.is_set():
                    break  # Speech has finished, exit thread!
                
                rec.AcceptWaveform(data)
                partial = json.loads(rec.PartialResult()).get("partial", "").lower().strip()
                if partial:
                    # Check for wake word + any text, or direct interrupt words
                    has_wake = any(re.search(rf'\b{re.escape(w)}\b', partial) for w in WAKE_WORDS)
                    has_interrupt = contains_interrupt_word(partial, INTERRUPT_WORDS)
                    if has_wake or has_interrupt:
                        print(f"[Barge-in] Instant interrupt detected: '{partial}' — stopping speech")
                        stop_speaking.set()
                        stop_task.set()
                        if has_wake and wake_listener:
                            wake_listener.interrupted_with_wake = True
                        break
        else:
            mic_q = queue.Queue()
            def audio_cb(indata, frames, time_info, status):
                mic_q.put(bytes(indata))
            with sd.RawInputStream(samplerate=SAMPLE_RATE, blocksize=1024,
                                   dtype='int16', channels=1, callback=audio_cb):
                has_started_speaking = False
                while not stop_task.is_set():
                    if stop_speaking.is_set():
                        break  # Already interrupted, exit
                    
                    if not is_speaking.is_set() and not is_busy.is_set():
                        break
                        
                    try:
                        data = mic_q.get(timeout=0.1)
                    except queue.Empty:
                        continue
                    
                    if is_speaking.is_set():
                        has_started_speaking = True
                        
                    if has_started_speaking and not is_speaking.is_set():
                        break  # Speech has finished, exit thread!
                    
                    rec.AcceptWaveform(data)
                    partial = json.loads(rec.PartialResult()).get("partial", "").lower().strip()
                    if partial:
                        # Check for wake word + any text, or direct interrupt words
                        has_wake = any(re.search(rf'\b{re.escape(w)}\b', partial) for w in WAKE_WORDS)
                        has_interrupt = contains_interrupt_word(partial, INTERRUPT_WORDS)
                        if has_wake or has_interrupt:
                            print(f"[Barge-in] Instant interrupt detected: '{partial}' — stopping speech")
                            stop_speaking.set()
                            stop_task.set()
                            break
    except Exception as e:
        print(f"[Barge-in] Error: {e}")

def _handle_quick_action(action):
    from system_control import media_play_pause, media_next, change_volume, get_volume
    if action == "pause":
        if music_player.is_playing:
            music_player.pause()
        else:
            media_play_pause()
        return True
    if action == "resume":
        if music_player.is_paused:
            music_player.resume()
        else:
            media_play_pause()
        return True
    if action in ("next", "skip"):
        if music_player.is_playing:
            music_player.next_track(speak)
        else:
            media_next()
        return True
    if action in ("stop", "stopped", "quiet", "cancel", "chup", "bas", "ruk", "ruko", "band"):
        stop_speaking.set()
        return True
    if action == "louder":
        change_volume(+10)
        speak(f"Volume {get_volume()}.")
        return True
    if action == "quieter":
        change_volume(-10)
        speak(f"Volume {get_volume()}.")
        return True
    return False

def main():
    global TTS_VOICE, TTS_ENABLED
    print("+-------------------------------------------------+")
    print("|  Luna AI Assistant                              |")
    print("|  Speak naturally: 'Luna what's the weather'     |")
    print("|  Quick: 'Luna pause' / 'Luna mute' = instant    |")
    print("|  Or say 'Luna' alone, then speak your command   |")
    print("+-------------------------------------------------+")

    # Pre-generate common audio phrases (runs once, cached to disk)
    print("[Startup] Caching audio phrases...")
    pre_generate_audio()
    
    # Start reminder daemon
    from reminder_engine import start_reminder_daemon
    start_reminder_daemon(speak)
    
    # Start the local web dashboard
    try:
        from dashboard import start_dashboard
        start_dashboard()
    except Exception as e:
        print("[Startup] Failed to start dashboard:", e)

    # DO NOT start widget or wake listener yet
    print("[Startup] Waiting for GUI to start AI...")
    
    from dashboard import TEXT_COMMAND_QUEUE
    
    while True: # Outer loop for AI start/stop
        ai_started = False
        while not ai_started:
            try:
                cmd = TEXT_COMMAND_QUEUE.get(timeout=1)
                if cmd == "__START_AI__":
                    ai_started = True
                elif isinstance(cmd, str) and cmd.startswith("__SET_VOICE__:"):
                    # Drain any duplicate __SET_VOICE__ commands from queue
                    latest_voice = cmd.split(":", 1)[1]
                    try:
                        while True:
                            peek = TEXT_COMMAND_QUEUE.get_nowait()
                            if isinstance(peek, str) and peek.startswith("__SET_VOICE__:"):
                                latest_voice = peek.split(":", 1)[1]
                            elif peek == "__START_AI__":
                                ai_started = True
                                break
                            # else discard other commands during drain
                    except queue.Empty:
                        pass
                    TTS_VOICE = latest_voice
                    with open(VOICE_CONFIG_PATH, "w") as f:
                        f.write(TTS_VOICE)
                    print(f"[Settings] Voice changed to {TTS_VOICE}")
                    speak("Voice updated.")
                elif isinstance(cmd, str) and cmd.startswith("__SET_VOICE_FEEDBACK__:"):
                    TTS_ENABLED = (cmd.split(":", 1)[1].strip().lower() == "true")
                    print(f"[Settings] Voice feedback set to {TTS_ENABLED}")
                elif isinstance(cmd, str) and cmd.startswith("__SET_STT_ENGINE__:"):
                    STT_ENGINE = cmd.split(":", 1)[1].strip().lower()
                    with open(STT_CONFIG_PATH, "w") as f:
                        f.write(STT_ENGINE)
                    print(f"[Settings] STT Engine set to {STT_ENGINE}")
                elif isinstance(cmd, str) and cmd.startswith("__"):
                    pass  # ignore other internal commands before AI start
                elif isinstance(cmd, str) and cmd.strip():
                    # Regular chat command — process it even before AI is started!
                    # This makes chat work without needing to start voice assistant
                    print(f"[Pre-AI Chat] {cmd}")
                    threading.Thread(target=process_command_with_done, args=(cmd, "text"), daemon=True).start()
            except queue.Empty:
                pass
            except KeyboardInterrupt:
                return

        try:
            global wake_listener_instance
            wake = WakeListener()
            wake_listener_instance = wake
            
            # Preload local Speech-to-Text engine in a background thread to prevent blocking startup
            print("[Startup] Preloading local Faster-Whisper & Silero VAD speech engines in the background...")
            threading.Thread(target=_get_luna_stt_engine, daemon=True).start()
            
        except FileNotFoundError as e:
            print(e)
            return

        # Start the visual widget
        start_widget()
        threading.Thread(target=_widget_watchdog, daemon=True).start()
        send_widget_state("idle")
        
        print("[Startup] Ready!")

        import dashboard
        dashboard.AI_ACTIVE = True

        # Startup greeting
        set_emotion("greeting")
        threading.Thread(target=speak, args=("Luna online.",), daemon=True).start()

        while True:
            try:
                cmd, source = wake.wait_for_wake()
                if not cmd:
                    is_busy.clear()
                    continue

                is_busy.set()

                # --- Text command from Web UI Dashboard ---
                if source == "text":
                    print(f"[Web Chat CMD] {cmd}")
                    if cmd == "__CLEAR_CHAT__":
                        chat_history.clear()
                        from memory_manager import save_chat_history
                        save_chat_history(chat_history)
                        speak("Chat history cleared.")
                    elif cmd == "__CLEAR_FACTS__":
                        from memory_manager import FACTS_FILE
                        import os, json
                        if os.path.exists(FACTS_FILE):
                            with open(FACTS_FILE, 'w') as f:
                                json.dump([], f)
                    elif cmd == "__STOP_AI__":
                        print("[Settings] Stopping AI loop")
                        speak("Shutting down voice assistant.")
                        kill_widget()
                        send_widget_state("quit")
                        import dashboard
                        dashboard.AI_ACTIVE = False
                        wake.stop_stream()
                        is_busy.clear()
                        continue
                    elif cmd == "__START_AI__":
                        print("[Settings] Starting AI loop")
                        import dashboard
                        dashboard.AI_ACTIVE = True
                        wake.start_stream()
                        start_widget()
                        send_widget_state("idle")
                        speak("Luna online.")
                        is_busy.clear()
                        continue
                    elif cmd.startswith("__SET_VOICE__:"):
                        latest_voice = cmd.split(":", 1)[1]
                        try:
                            while True:
                                peek = TEXT_COMMAND_QUEUE.get_nowait()
                                if isinstance(peek, str) and peek.startswith("__SET_VOICE__:"):
                                    latest_voice = peek.split(":", 1)[1]
                                else:
                                    TEXT_COMMAND_QUEUE.put(peek)
                                    break
                        except queue.Empty:
                            pass
                        TTS_VOICE = latest_voice
                        with open(VOICE_CONFIG_PATH, "w") as f:
                            f.write(TTS_VOICE)
                        print(f"[Settings] Voice changed to {TTS_VOICE}")
                        speak("Voice updated.")
                    elif cmd.startswith("__SET_VOICE_FEEDBACK__:"):
                        TTS_ENABLED = (cmd.split(":", 1)[1].strip().lower() == "true")
                        print(f"[Settings] Voice feedback set to {TTS_ENABLED}")
                    elif cmd.startswith("__SET_STT_ENGINE__:"):
                        STT_ENGINE = cmd.split(":", 1)[1].strip().lower()
                        with open(STT_CONFIG_PATH, "w") as f:
                            f.write(STT_ENGINE)
                        print(f"[Settings] STT Engine changed to {STT_ENGINE}")
                        speak("Speech recognition engine updated.")
                    elif cmd == "__SHOW_WIDGET__":
                        start_widget()
                        print("[Settings] Widget started")
                    elif cmd == "__HIDE_WIDGET__":
                        kill_widget()
                        print("[Settings] Widget stopped")
                    else:
                        stop_task.clear()
                        import dashboard
                        if getattr(dashboard, 'AI_ACTIVE', False):
                            threading.Thread(target=barge_in_listener, args=(wake,), daemon=True).start()
                        process_command_with_done(cmd, "text")
                    is_busy.clear()
                    continue

                play_chime()  # instant audio feedback when Luna keyword is recognized

                # --- Quick action (pause/mute/next) ---
                if source == "quick" and cmd:
                    print(f"[Quick Action] {cmd}")
                    _handle_quick_action(cmd)
                    is_busy.clear()
                    continue

                # --- Greeting/Call Detected ("hello luna", "okay luna", "luna") ---
                if cmd == "__GREETING_PROMPT__":
                    speak(random.choice(["Yes? How can I help you?", "I'm listening.", "Yes? What can I do for you?"]))
                    while is_speaking.is_set():
                        time.sleep(0.05)
                    
                    print("[Listening for follow-up command...]")
                    follow_cmd = listen_for_command(timeout=7)
                    if follow_cmd:
                        print(f"[Follow-up CMD] {follow_cmd}")
                        stop_task.clear()
                        import dashboard
                        if getattr(dashboard, 'AI_ACTIVE', False):
                            threading.Thread(target=barge_in_listener, args=(wake,), daemon=True).start()
                        process_command_with_done(follow_cmd, "voice")
                    is_busy.clear()
                    continue

                # --- Direct Command with "Luna" included ---
                print(f"[Executing Luna Command] '{cmd}'")
                stop_task.clear()
                import dashboard
                if getattr(dashboard, 'AI_ACTIVE', False):
                    threading.Thread(target=barge_in_listener, args=(wake,), daemon=True).start()
                process_command_with_done(cmd, "voice")

            except KeyboardInterrupt:
                set_emotion("farewell")
                speak(random.choice(FAREWELLS))
                print("\nBye!")
                send_widget_state("quit")
                kill_widget()
                break
            except Exception as e:
                print("[MAIN] error:", e)
            finally:
                is_busy.clear()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "widget.py":
        from PyQt5.QtWidgets import QApplication
        from widget import CyberpunkReactorWidget
        app = QApplication(sys.argv)
        ex = CyberpunkReactorWidget()
        ex.show()
        sys.exit(app.exec())
    else:
        main()
