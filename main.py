import speech_recognition as sr
import webbrowser
import pyttsx3
import requests
from urllib.parse import quote_plus
from google import genai
from google.genai import types
import pygame
import os
import pywhatkit as kit
import threading
import asyncio
import edge_tts
import tempfile
import difflib
import time
import ctypes  # for LockWorkStation on Windows
import concurrent.futures
from website_handler import try_manual_site_open, smart_open_website


# ------------------ Config ------------------
DEVICE_INDEX = None  # set to an int if you want to force a mic (use list_mics.py to find index)
WAKE_WORDS = ["ok luna", "okay luna", "ok, luna", "okay luma", "okluna", "hey luna", "hello luna"]
CHUNK_DURATION = 3        # seconds per background chunk
FUZZY_CUTOFF = 0.55       # fuzzy match sensitivity

# Smart TLDs includes .ac.in for universities
SMART_TLDS = [
    ".com", ".in", ".co.in", ".org", ".net",
    ".gov", ".gov.in", ".edu", ".info",
    ".app", ".io", ".tech", ".store",
    ".co", ".me", ".ac.in"
]
# Timeouts for domain checking (tweak if network is slow)
FAST_CHECK_TIMEOUT = 0.8    # seconds for each quick HTTP check
PARALLEL_WAIT = 0.9         # seconds to wait for any parallel check to succeed
CHECK_TIMEOUT = 2           # fallback check timeout if needed
# --------------------------------------------

r = sr.Recognizer()
newsapi = "a4e6b8d0192f4bf3a9a5eb6b1aed52bb"
stop_flag = False  # Global flag to stop speaking

# ----------------- TTS (edge-tts) -----------------
def get_temp_mp3_path():
    temp_dir = tempfile.gettempdir()
    return os.path.join(temp_dir, "commands.mp3")


async def edge_tts_async(text, out_path):
    communicate = edge_tts.Communicate(
        text,
        "en-IN-NeerjaNeural",
        rate="+15%"
    )
    await communicate.save(out_path)


def listen_for_stop_during_speech():
    # Runs in background while speak() plays audio to allow 'stop' voice interrupt.
    global stop_flag
    local_rec = sr.Recognizer()
    try:
        with sr.Microphone(device_index=DEVICE_INDEX) as source:
            local_rec.adjust_for_ambient_noise(source, duration=0.4)
            # Listen briefly for stop word
            audio = local_rec.listen(source, timeout=3, phrase_time_limit=3)
            try:
                text = local_rec.recognize_google(audio).lower()
                if "stop" in text:
                    stop_flag = True
                    try:
                        pygame.mixer.music.stop()
                    except Exception:
                        pass
                    print("Speech stopped by voice command.")
            except sr.UnknownValueError:
                pass
            except sr.RequestError:
                pass
    except Exception:
        # ignore microphone errors here (don't crash speak)
        pass


def speak(text):
    # Speak text using edge-tts + pygame. Allows interruption via 'stop' voice command.
    global stop_flag
    stop_flag = False

    out_path = get_temp_mp3_path()

    # Generate TTS
    try:
        asyncio.run(edge_tts_async(text, out_path))
    except Exception as e:
        print("TTS generation failed:", e)
        return

    try:
        pygame.init()
        pygame.mixer.init()
        pygame.mixer.music.load(out_path)
        pygame.mixer.music.play()
    except Exception as e:
        print("Pygame playback failed:", e)
        if os.path.exists(out_path):
            os.remove(out_path)
        return

    # Start a small background listener to detect "stop"
    stopper = threading.Thread(target=listen_for_stop_during_speech, daemon=True)
    stopper.start()

    # Wait until playback finishes or stop_flag set
    while pygame.mixer.music.get_busy():
        if stop_flag:
            break
        pygame.time.Clock().tick(10)

    try:
        pygame.mixer.music.unload()
    except Exception:
        pass

    if os.path.exists(out_path):
        try:
            os.remove(out_path)
        except Exception:
            pass

# ----------------- AI / Helpers -----------------
def AIProcess(command):
    client = genai.Client(api_key="AIzaSyCQz3IzORsZ4tjcKb_AGgLgjCKn-SNkQEo",)

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents = f"Answer briefly and clearly in 2-3 sentences: {(command)}",
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_budget=0)
        ),
    )

    return response.text.replace("*", "")


def shutdown_pc():
    # Immediately shutdown the PC
    speak("Shutting down the computer now.")
    # will execute after speak returns (speak blocks until TTS finishes)
    try:
        if os.name == 'nt':
            os.system("shutdown /s /t 1")
        else:
            # Linux/MacOS alternatives (may require sudo)
            os.system("shutdown -h now")
    except Exception as e:
        print("Shutdown failed:", e)


def restart_pc():
    # Restart the PC
    speak("Restarting the computer now.")
    try:
        if os.name == 'nt':
            os.system("shutdown /r /t 1")
        else:
            # Linux/MacOS alternatives (may require sudo)
            os.system("reboot")
    except Exception as e:
        print("Restart failed:", e)


def lock_pc():
    # Lock the workstation (Windows). On other OS, speak unsupported.
    try:
        if os.name == 'nt':
            ctypes.windll.user32.LockWorkStation()
        else:
            speak("Locking the workstation is not supported on this operating system.")
    except Exception as e:
        print("Lock failed:", e)
        speak("I couldn't lock the workstation.")

# ----------------- Fast concurrent domain checks -----------------
def is_domain_alive_quick(domain, timeout=FAST_CHECK_TIMEOUT):
    """
    Quick check if a domain is alive. Uses HEAD first, then GET fallback.
    This is intended to be short (timeout small).
    """
    try:
        url = domain if domain.startswith("http") else "https://" + domain
        # try HEAD (some servers block HEAD, so fallback to GET)
        try:
            r = requests.head(url, timeout=timeout, allow_redirects=True)
            if 200 <= r.status_code < 400:
                return True
        except Exception:
            r = requests.get(url, timeout=timeout, allow_redirects=True, stream=True)
            if 200 <= r.status_code < 400:
                return True
    except Exception:
        return False
    return False

# ----------------- Fast smart website opener (parallel) -----------------
def smart_open_website(spoken_phrase):
    """
    Faster smart_open_website:
    - Builds a prioritized list of candidates (.com/.in/.co.in/.ac.in etc.)
    - Runs quick parallel checks and opens the first responsive one.
    - If nothing responds within PARALLEL_WAIT, opens compact + .com immediately (optimistic).
    """
    phrase = spoken_phrase.lower().strip()

    # Remove filler words
    for w in ["website", "site", "official", "page", "the"]:
        phrase = phrase.replace(" " + w + " ", " ")
        phrase = phrase.replace(w + " ", "")
        phrase = phrase.replace(" " + w, "")
    phrase = phrase.strip()

    if not phrase:
        speak("Please say a website name.")
        return

    # If user already provided a dotted domain like example.com
    if "." in phrase and not phrase.startswith("http"):
        domain = phrase.replace(" ", "")
        if is_domain_alive_quick(domain):
            speak(f"Opening {domain}")
            webbrowser.open("https://" + domain)
            return
        # otherwise fall through to candidate checks

    compact = phrase.replace(" ", "")
    hyphen = phrase.replace(" ", "-")

    # Prioritized candidates (most likely first)
    prioritized_tlds = [".com", ".in", ".co.in", ".ac.in", ".org", ".net", ".io", ".app"]
    candidates = []

    # first, try compact with likely tlds + www variants (in order)
    for tld in prioritized_tlds:
        candidates.append(compact + tld)
        candidates.append("www." + compact + tld)

    # also try hyphenated ones (rare)
    for tld in prioritized_tlds:
        candidates.append(hyphen + tld)
        candidates.append("www." + hyphen + tld)

    # ensure uniqueness
    seen = set()
    final_candidates = []
    for c in candidates:
        c = c.strip()
        if c and c not in seen:
            seen.add(c)
            final_candidates.append(c)

    # Run quick parallel checks and open first that responds
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(final_candidates))) as ex:
        future_to_domain = {ex.submit(is_domain_alive_quick, dom): dom for dom in final_candidates}
        try:
            done_iter = concurrent.futures.as_completed(future_to_domain, timeout=PARALLEL_WAIT)
            for fut in done_iter:
                domain = future_to_domain[fut]
                try:
                    ok = fut.result()
                except Exception:
                    ok = False
                if ok:
                    speak(f"Opening {domain.replace('www.', '')}")
                    webbrowser.open("https://" + domain if not domain.startswith("http") else domain)
                    # cancel remaining futures (best-effort)
                    for f in future_to_domain:
                        if not f.done():
                            f.cancel()
                    return
        except concurrent.futures.TimeoutError:
            # none finished successfully within PARALLEL_WAIT
            pass

    # Fallback: open compact .com immediately (optimistic, fastest UX)
    fallback = compact + ".com"
    speak(f"Opening {compact}")
    webbrowser.open("https://" + fallback)

# ----------------- Main command processor -----------------
# ----------------- Main command processor -----------------
def processCommand(c):
    if not c:
        return
    c_lower = c.lower().strip()

    # WEBSITE OPENING
    if c_lower.startswith("open "):
        phrase = c_lower.replace("open", "", 1).strip()

        # 1) Try manual mapped sites FIRST (fastest)
        if try_manual_site_open(phrase, speak):
            return

        # 2) If manual not matched → use smart opener
        smart_open_website(phrase)
        return

    # System controls: shutdown/restart/lock
    if "shutdown" in c_lower or "shut down" in c_lower:
        shutdown_pc()
        return

    if "restart" in c_lower or "reboot" in c_lower or "re-start" in c_lower or "re start" in c_lower:
        restart_pc()
        return

    if "lock" in c_lower or "lock screen" in c_lower or "lock computer" in c_lower or "lock workstation" in c_lower:
        lock_pc()
        return

    # Play music
    if "play" == c_lower or c_lower.startswith("play "):
        song = " ".join(c_lower.split(" ")[1:]).strip()
        if song:
            speak(f"Playing {song} on YouTube")
            kit.playonyt(song)
        else:
            speak("Please say the song name after play.")
        return

    # News
    if "news" in c_lower:
        try:
            r = requests.get(
                f"https://newsapi.org/v2/everything?q=India&language=en&sortBy=publishedAt&apiKey={newsapi}"
            )
            if r.status_code == 200:
                data = r.json()
                articles = data.get('articles', [])
            else:
                articles = []
        except Exception:
            articles = []

        if not articles:
            speak("Sorry, I couldn't find any news right now.")
        else:
            speak("Here are the top headlines.")
            for article in articles[:4]:
                title = article.get('title', '')
                if title:
                    speak(title)
        return

    # Default: AI answers via Gemini
    output = AIProcess(c)
    speak(output)


# ----------------- Background wake-listening -----------------
recognizer = sr.Recognizer()
recognizer.dynamic_energy_threshold = True
recognizer.energy_threshold = 120  # tune if needed

background_stop_fn = None
processing_command = threading.Event()

def is_wake_word(text):
    if not text:
        return False
    text = text.lower()
    # direct substring match
    for w in WAKE_WORDS:
        if w in text:
            return True
    # fuzzy fallback
    best = difflib.get_close_matches(text, WAKE_WORDS, n=1, cutoff=FUZZY_CUTOFF)
    return bool(best)

def background_callback(rec, audio):
    # Callback run by listen_in_background for short audio chunks.
    # If currently processing, ignore
    if processing_command.is_set():
        return

    try:
        result = rec.recognize_google(audio, show_all=True)
        text = None
        if isinstance(result, dict):
            alts = result.get("alternative", [])
            if alts:
                text = alts[0].get("transcript", "")
        elif isinstance(result, str):
            text = result

        if text:
            print("Background heard:", text)
            if is_wake_word(text):
                print("Wake word detected:", text)
                # Signal that we're handling a command and stop background listening
                processing_command.set()
                stop_background_listener(wait=False)
                # Handle wake/command on new thread so callback returns quickly
                threading.Thread(target=handle_wake_and_command, daemon=True).start()
    except sr.UnknownValueError:
        pass
    except sr.RequestError as e:
        print("Google STT background request error:", e)
    except Exception as e:
        print("Background callback error:", e)

def start_background_listener():
    # Start listen_in_background using configured DEVICE_INDEX and CHUNK_DURATION.
    global background_stop_fn
    if background_stop_fn is not None:
        # already running
        return
    try:
        mic_args = {}
        if DEVICE_INDEX is not None:
            mic_args['device_index'] = DEVICE_INDEX
        m = sr.Microphone(**mic_args)
        background_stop_fn = recognizer.listen_in_background(m, background_callback, phrase_time_limit=CHUNK_DURATION)
        print("Background wake listening started.")
    except Exception as e:
        print("Failed to start background listener:", e)

def stop_background_listener(wait=True):
    # Stop the background listener (if running).
    global background_stop_fn
    if background_stop_fn:
        try:
            background_stop_fn(wait_for_stop=wait)
        except TypeError:
            # older versions of speech_recognition use different param names
            try:
                background_stop_fn(wait)
            except Exception:
                pass
        except Exception:
            pass
        background_stop_fn = None
    print("Background listener stopped.")

def handle_wake_and_command():
    # Called when wake word detected. Acknowledge, listen for full command and process it.
    try:
        # Acknowledge
        speak("Yes master, I'm listening.")  # this will use its own stop-listener thread

        # Now listen for the user's command (blocking)
        with sr.Microphone(device_index=DEVICE_INDEX) as source:
            recognizer_local = sr.Recognizer()
            recognizer_local.adjust_for_ambient_noise(source, duration=0.5)
            print("Listening for command now...")
            audio = recognizer_local.listen(source, timeout=8, phrase_time_limit=8)

        try:
            command_text = recognizer_local.recognize_google(audio)
            print("Command recognized:", command_text)
            processCommand(command_text)
        except sr.UnknownValueError:
            print("Couldn't understand command.")
            speak("Sorry, I didn't catch that.")
        except sr.RequestError as e:
            print("Speech API error while processing command:", e)
            speak("There was a problem with the speech service.")
    except Exception as e:
        print("Error in handle_wake_and_command:", e)
    finally:
        # Clear processing flag and restart background listening
        processing_command.clear()
        # Short pause to allow microphone to be released
        time.sleep(0.2)
        start_background_listener()

# ----------------- Main -----------------
if __name__ == "__main__":
    print("Starting assistant, initializing background wake listener...")
    # Start background listener
    start_background_listener()
    # Give a short initialization TTS (optional)
    speak("Initializing")

    print("Assistant ready. Say the wake word at any time.")
    try:
        # Keep main thread alive
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Exiting...")
        stop_background_listener(wait=True)
