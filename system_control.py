"""
system_control.py — Window management, volume, brightness, media keys.

Features:
  • Switch to / focus any open window   ("switch to chrome")
  • Minimize / maximize / close active window
  • Minimize all windows  ("minimize all", "show desktop")
  • Volume up / down / mute / set to %
  • Brightness up / down / set to %
  • Media keys: play/pause, next track, previous track
  • Screenshot
"""

import os
import re
import ctypes
import difflib
from ctypes import cast, POINTER

try:
    import pygetwindow as gw
    GW_OK = True
except ImportError:
    GW_OK = False

try:
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    PYCAW_OK = True
except ImportError:
    PYCAW_OK = False

try:
    import screen_brightness_control as sbc
    SBC_OK = True
except ImportError:
    SBC_OK = False

# ------------------------------------------------------------------
# VOLUME  (via pycaw — controls Windows master volume)
# ------------------------------------------------------------------
def _get_volume_interface():
    if not PYCAW_OK:
        return None
    try:
        import comtypes
        comtypes.CoInitialize()   # required when called from a non-main thread
    except Exception:
        pass
    try:
        devices = AudioUtilities.GetSpeakers()
        # Newer pycaw versions expose EndpointVolume directly
        if hasattr(devices, 'EndpointVolume'):
            return devices.EndpointVolume
        # Fallback for older pycaw
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        return cast(interface, POINTER(IAudioEndpointVolume))
    except Exception:
        return None

def set_volume(level_percent: int):
    """level_percent: 0-100"""
    vol = _get_volume_interface()
    if not vol:
        return False
    level_percent = max(0, min(100, level_percent))
    # Windows expects a scalar 0.0-1.0
    vol.SetMasterVolumeLevelScalar(level_percent / 100.0, None)
    return True

def get_volume() -> int:
    vol = _get_volume_interface()
    if not vol:
        return 0
    return int(round(vol.GetMasterVolumeLevelScalar() * 100))

def change_volume(delta: int):
    cur = get_volume()
    return set_volume(cur + delta)

def mute_toggle():
    vol = _get_volume_interface()
    if not vol:
        return False
    vol.SetMute(not vol.GetMute(), None)
    return True

# ------------------------------------------------------------------
# BRIGHTNESS
# ------------------------------------------------------------------
def set_brightness(level: int):
    if not SBC_OK:
        return False
    try:
        sbc.set_brightness(max(0, min(100, level)))
        return True
    except Exception as e:
        print("[brightness]", e)
        return False

def get_brightness() -> int:
    if not SBC_OK:
        return 0
    try:
        b = sbc.get_brightness()
        return int(b[0] if isinstance(b, list) else b)
    except Exception:
        return 0

def change_brightness(delta: int):
    return set_brightness(get_brightness() + delta)

# ------------------------------------------------------------------
# WINDOW CONTROL
# ------------------------------------------------------------------
def list_windows() -> list[str]:
    if not GW_OK:
        return []
    return [w.title for w in gw.getAllWindows() if w.title.strip()]

def focus_window(name: str) -> bool:
    """Bring the window whose title best matches `name` to the foreground."""
    if not GW_OK:
        return False
    name_raw = name.lower().strip()
    if not name_raw:
        return False

    ALIASES = {
        "brave browser": "brave",
        "chrome browser": "chrome",
        "google chrome": "chrome",
        "edge browser": "edge",
        "ms edge": "edge",
        "firefox browser": "firefox",
        "vs code": "code",
        "vscode": "code",
        "visual studio code": "code",
        "file explorer": "explorer",
        "my computer": "this pc",
    }
    
    query = ALIASES.get(name_raw, name_raw)
    clean_query = re.sub(r'\b(browser|app|application|window|ide)\b', '', query).strip()
    if not clean_query:
        clean_query = query

    windows = [w for w in gw.getAllWindows() if w.title.strip()]
    if not windows:
        return False

    def match_score(title: str, q: str) -> int:
        title_lower = title.lower()
        score = 0
        if title_lower.endswith(q):
            score += 15
        if title_lower == q:
            score += 30
        if q in title_lower:
            score += 10
        if "legacy" in title_lower or "helper" in title_lower or "extension" in title_lower:
            score -= 50
        return score

    # 1) Direct substring match on raw name, alias query, or clean query
    matches = []
    for w in windows:
        t_low = w.title.lower()
        if query in t_low or clean_query in t_low or name_raw in t_low:
            matches.append(w)
            
    if matches:
        matches.sort(key=lambda w: max(match_score(w.title, query), match_score(w.title, clean_query)), reverse=True)
    
    # 2) Token word match fallback (if query has unique words like 'brave')
    if not matches and len(clean_query) >= 3:
        for w in windows:
            t_low = w.title.lower()
            if any(word in t_low for word in clean_query.split() if len(word) >= 3):
                matches.append(w)
        if matches:
            matches.sort(key=lambda w: match_score(w.title, clean_query), reverse=True)

    # 3) Fuzzy fallback
    if not matches:
        titles = [w.title.lower() for w in windows]
        close = difflib.get_close_matches(clean_query, titles, n=1, cutoff=0.4)
        if close:
            matches = [w for w in windows if w.title.lower() == close[0]]
            
    if not matches:
        return False

    w = matches[0]
    try:
        if w.isMinimized:
            w.restore()
        w.activate()
        return True
    except Exception as e:
        # pygetwindow sometimes throws on activation — retry via WinAPI
        try:
            hwnd = w._hWnd
            ctypes.windll.user32.ShowWindow(hwnd, 9)   # SW_RESTORE
            ctypes.windll.user32.SetForegroundWindow(hwnd)
            return True
        except Exception as e2:
            print("[focus]", e2)
            return False

def minimize_active():
    ctypes.windll.user32.ShowWindow(ctypes.windll.user32.GetForegroundWindow(), 6)  # SW_MINIMIZE

def maximize_active():
    ctypes.windll.user32.ShowWindow(ctypes.windll.user32.GetForegroundWindow(), 3)  # SW_MAXIMIZE

def close_active():
    hwnd = ctypes.windll.user32.GetForegroundWindow()
    ctypes.windll.user32.PostMessageW(hwnd, 0x0010, 0, 0)   # WM_CLOSE

def minimize_all():
    # Shell.Application Minimizes all windows (same as Win+D)
    try:
        import win32com.client
        shell = win32com.client.Dispatch("Shell.Application")
        shell.MinimizeAll()
    except Exception:
        # fallback: send Win+D via keybd_event
        VK_LWIN, VK_D = 0x5B, 0x44
        ctypes.windll.user32.keybd_event(VK_LWIN, 0, 0, 0)
        ctypes.windll.user32.keybd_event(VK_D, 0, 0, 0)
        ctypes.windll.user32.keybd_event(VK_D, 0, 2, 0)
        ctypes.windll.user32.keybd_event(VK_LWIN, 0, 2, 0)

# ------------------------------------------------------------------
# MEDIA KEYS  (play/pause, next, prev — works with Spotify, YouTube, etc.)
# ------------------------------------------------------------------
VK_MEDIA_PLAY_PAUSE = 0xB3
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_VOLUME_UP        = 0xAF
VK_VOLUME_DOWN      = 0xAE
VK_VOLUME_MUTE      = 0xAD
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP       = 0x0002

def _press(vk):
    flags_down = KEYEVENTF_EXTENDEDKEY if vk in (0xB0, 0xB1, 0xB3, 0xAF, 0xAE, 0xAD) else 0
    flags_up = (KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP) if vk in (0xB0, 0xB1, 0xB3, 0xAF, 0xAE, 0xAD) else KEYEVENTF_KEYUP
    ctypes.windll.user32.keybd_event(vk, 0, flags_down, 0)
    ctypes.windll.user32.keybd_event(vk, 0, flags_up, 0)

def media_play_pause(): _press(VK_MEDIA_PLAY_PAUSE)
def media_next():       _press(VK_MEDIA_NEXT_TRACK)
def media_prev():       _press(VK_MEDIA_PREV_TRACK)

# ------------------------------------------------------------------
# SCREENSHOT
# ------------------------------------------------------------------
def take_screenshot(save_path: str | None = None) -> str | None:
    import time as _t
    if not save_path:
        save_path = os.path.expanduser(f"~/Pictures/Luna_{int(_t.time())}.png")
    
    # 1. On Windows, use out-of-process PowerShell to prevent Pillow GDI access violations
    if os.name == "nt":
        import subprocess
        abs_path = os.path.abspath(save_path).replace("/", "\\")
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms,System.Drawing; "
            "$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
            "$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height; "
            "$g = [System.Drawing.Graphics]::FromImage($bmp); "
            f"$g.CopyFromScreen($b.X, $b.Y, 0, 0, $bmp.Size); "
            f"$bmp.Save('{abs_path}'); "
            "$g.Dispose(); $bmp.Dispose()"
        )
        try:
            r = subprocess.run(["powershell", "-Command", ps], capture_output=True, text=True, timeout=8)
            if r.returncode == 0 and os.path.exists(save_path):
                return save_path
        except Exception as e:
            print("[screenshot PS error]", e)

    # 2. Cross-platform or local fallback using PIL ImageGrab
    try:
        from PIL import ImageGrab
        img = ImageGrab.grab(all_screens=True)
        img.save(save_path)
        return save_path
    except Exception as e:
        print("[screenshot PIL error]", e)
        return None

# ------------------------------------------------------------------
# BLUETOOTH & WIFI CONTROL  (via WinRT Radio API inside PowerShell)
# ------------------------------------------------------------------
def set_radio_state(kind: str, turn_on: bool) -> tuple[bool, str]:
    """
    kind: 'Bluetooth' or 'WiFi'
    turn_on: True (On) or False (Off)
    """
    import subprocess
    state_str = "On" if turn_on else "Off"
    ps_script = f"""
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | ? {{ 
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' 
    }})[0]
    Function Await($WinRtTask, $ResultType) {{
        $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
        $netTask = $asTask.Invoke($null, @($WinRtTask))
        $netTask.Wait(-1) | Out-Null
        $netTask.Result
    }}
    [Windows.Devices.Radios.Radio,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
    [Windows.Devices.Radios.RadioAccessStatus,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
    Await ([Windows.Devices.Radios.Radio]::RequestAccessAsync()) ([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null
    $radios = Await ([Windows.Devices.Radios.Radio]::GetRadiosAsync()) ([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]])
    $radio = $radios | ? {{ $_.Kind -eq '{kind}' }}
    if ($radio) {{
        [Windows.Devices.Radios.RadioState,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
        Await ($radio.SetStateAsync([Windows.Devices.Radios.RadioState]::{state_str})) ([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null
        Write-Host "SUCCESS"
    }} else {{
        Write-Host "NOT_FOUND"
    }}
    """
    try:
        res = subprocess.run(
            ["powershell", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            capture_output=True, text=True, timeout=8
        )
        output = res.stdout.strip()
        if "SUCCESS" in output:
            return True, f"Bluetooth is now {'on' if turn_on else 'off'}." if kind == "Bluetooth" else f"Wi-Fi is now {'on' if turn_on else 'off'}."
        elif "NOT_FOUND" in output:
            return False, f"I couldn't find a {kind} adapter on your system."
        else:
            return False, f"I encountered an error trying to control {kind}."
    except Exception as e:
        print("[Radio Control] error:", e)
        return False, f"I couldn't access the system settings."

# ------------------------------------------------------------------
# MICROPHONE CONTROL  (via Windows Core Audio APIs via pycaw)
# ------------------------------------------------------------------
def mute_microphone_toggle(mute_state: bool = None) -> tuple[bool, str]:
    if not PYCAW_OK:
        return False, "Audio controls are not available."
    try:
        import comtypes
        comtypes.CoInitialize()
    except Exception:
        pass
    try:
        try:
            device = AudioUtilities.GetMicrophone()
        except AttributeError:
            from pycaw.pycaw import IMMDeviceEnumerator, EDataFlow, ERole
            from comtypes import GUID
            CLSID_MMDeviceEnumerator = GUID('{BCDE0395-E52F-467C-8E3D-C4579291692E}')
            enumerator = comtypes.CoCreateInstance(
                CLSID_MMDeviceEnumerator,
                IMMDeviceEnumerator,
                CLSCTX_ALL
            )
            device = enumerator.GetDefaultAudioEndpoint(EDataFlow.eCapture.value, ERole.eConsole.value)
            
        if not device:
            return False, "No microphone device found."
            
        interface = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        vol = cast(interface, POINTER(IAudioEndpointVolume))
        
        if mute_state is None:
            new_mute = not vol.GetMute()
        else:
            new_mute = mute_state
            
        vol.SetMute(new_mute, None)
        return True, f"Microphone is now {'muted' if new_mute else 'unmuted'}."
    except Exception as e:
        print("[Mic Mute] error:", e)
        return False, "I couldn't control the microphone state."

# ------------------------------------------------------------------
# SLEEP PC
# ------------------------------------------------------------------
def sleep_pc():
    try:
        import ctypes
        ctypes.windll.PowrProf.SetSuspendState(0, 1, 0)
    except Exception as e:
        print("[Sleep PC] error:", e)

# ------------------------------------------------------------------
# SMART PROCESS TERMINATOR (CLOSE APPS)
# ------------------------------------------------------------------
def kill_process(app_name: str) -> tuple[bool, str]:
    import psutil
    app_name = app_name.lower().strip()
    if not app_name:
        return False, "Please specify which application to close."
    killed = []
    # Avoid accidental critical system process termination
    protected_processes = ["system", "idle", "svchost", "explorer", "wininit", "winlogon", "lsass", "csrss", "services", "main.py", "python.exe", "electron.exe", "widget.py", "dashboard.py", "window", "this", "tab"]
    if any(p in app_name for p in protected_processes):
        return False, f"I cannot close critical system processes or system features like {app_name}."

    for proc in psutil.process_iter(['pid', 'name']):
        try:
            name = proc.info['name']
            if name and app_name in name.lower():
                # Prevent terminating our own interpreter/electron process
                if any(p in name.lower() for p in ["python", "electron", "luna-desktop"]):
                    continue
                proc.terminate()
                killed.append(name)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    if killed:
        unique_killed = list(set(killed))
        return True, f"Closed {', '.join(unique_killed)}."
    return False, f"I couldn't find any running application named {app_name}."

# ------------------------------------------------------------------
# VIRTUAL DESKTOP MANAGEMENT
# ------------------------------------------------------------------
def handle_virtual_desktop(action: str) -> tuple[bool, str]:
    try:
        import pyautogui
        pyautogui.PAUSE = 0.1
        if action == "create":
            pyautogui.hotkey('ctrl', 'win', 'd')
            return True, "Created a new virtual desktop."
        elif action == "next":
            pyautogui.hotkey('ctrl', 'win', 'right')
            return True, "Switched to the next virtual desktop."
        elif action == "prev":
            pyautogui.hotkey('ctrl', 'win', 'left')
            return True, "Switched to the previous virtual desktop."
        elif action == "close":
            pyautogui.hotkey('ctrl', 'win', 'f4')
            return True, "Closed the current virtual desktop."
    except Exception as e:
        print("[Virtual Desktop] error:", e)
        return False, "I couldn't control the virtual desktops."
    return False, "Invalid desktop action."

# ------------------------------------------------------------------
# SYSTEM RESOURCE HOG SCANNER
# ------------------------------------------------------------------
def get_resource_hogs() -> str:
    import psutil
    try:
        processes = []
        for proc in psutil.process_iter(['name', 'cpu_percent', 'memory_percent']):
            try:
                cpu = proc.info.get('cpu_percent') or 0.0
                mem = proc.info.get('memory_percent') or 0.0
                name = proc.info.get('name') or "Unknown"
                if name != "Idle" and name != "System Idle Process" and "python" not in name.lower():
                    processes.append({"name": name, "cpu": cpu, "mem": mem})
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        
        if not processes:
            return "I couldn't scan running processes."
        
        top_cpu = max(processes, key=lambda p: p["cpu"])
        top_mem = max(processes, key=lambda p: p["mem"])
        
        response = []
        if top_cpu["cpu"] > 15.0:
            response.append(f"{top_cpu['name']} is using the most CPU at {round(top_cpu['cpu'])} percent.")
        if top_mem["mem"] > 4.0:
            response.append(f"{top_mem['name']} is consuming the most memory at {round(top_mem['mem'], 1)} percent of your total RAM.")
        
        if not response:
            return "No single application is consuming high resources right now. Your system is running smoothly."
        return " ".join(response)
    except Exception as e:
        print("[Resource Hogs] error:", e)
        return "I couldn't scan your system resources right now."

# ------------------------------------------------------------------
# PUBLIC ROUTER  — call this from main.py
# ------------------------------------------------------------------
def handle_system_command(c: str, speak, music_player=None) -> bool:
    """Return True if the command was handled."""
    if os.name != "nt":
        return False
    cl = c.lower().strip()

    # ---------- BLUETOOTH & WIFI ----------
    if "bluetooth" in cl:
        on = any(k in cl for k in ["turn on", "enable", "activate", "start", "on"])
        off = any(k in cl for k in ["turn off", "disable", "deactivate", "stop", "off"])
        if on or off:
            speak(f"Turning {'on' if on else 'off'} Bluetooth...")
            success, msg = set_radio_state("Bluetooth", on)
            speak(msg)
            return True
            
    if "wifi" in cl or "wi-fi" in cl:
        on = any(k in cl for k in ["turn on", "enable", "activate", "start", "on"])
        off = any(k in cl for k in ["turn off", "disable", "deactivate", "stop", "off"])
        if on or off:
            speak(f"Turning {'on' if on else 'off'} Wi-Fi...")
            success, msg = set_radio_state("WiFi", on)
            speak(msg)
            return True

    # ---------- VOLUME ----------
    if "mute" in cl or "unmute" in cl:
        mute_toggle()
        speak("Muted." if "unmute" not in cl else "Unmuted.")
        return True

    # "set volume to 40"  /  "volume 40 percent"
    m = re.search(r"(?:volume|sound)\s*(?:to|at|is|level)?\s*(\d{1,3})", cl)
    if m:
        lvl = int(m.group(1))
        if lvl > 100 and str(lvl).startswith('2'):
            lvl = int(str(lvl)[1:])
        lvl = max(0, min(100, lvl))
        set_volume(lvl)
        speak(f"Volume set to {lvl} percent.")
        return True

    m_inc = re.search(r"(?:increase volume|volume up|turn up volume|louder)\s*(?:by)?\s*(\d{1,3})", cl)
    if m_inc:
        delta = int(m_inc.group(1))
        change_volume(delta)
        speak(f"Volume {get_volume()} percent.")
        return True

    m_dec = re.search(r"(?:decrease volume|volume down|turn down volume|lower volume|quieter)\s*(?:by)?\s*(\d{1,3})", cl)
    if m_dec:
        delta = int(m_dec.group(1))
        change_volume(-delta)
        speak(f"Volume {get_volume()} percent.")
        return True

    if any(p in cl for p in ["volume up", "increase volume", "louder", "turn up volume", "turn up the volume"]):
        change_volume(+10)
        speak(f"Volume {get_volume()} percent.")
        return True
    if any(p in cl for p in ["volume down", "decrease volume", "quieter", "lower volume", "turn down volume", "turn down the volume"]):
        change_volume(-10)
        speak(f"Volume {get_volume()} percent.")
        return True
    if "max volume" in cl or "full volume" in cl:
        set_volume(100)
        speak("Volume maxed out.")
        return True
    if "minimum volume" in cl or "zero volume" in cl:
        set_volume(0)
        speak("Volume at zero.")
        return True

    # ---------- BRIGHTNESS ----------
    m = re.search(r"brightness\s*(?:to|at|is)?\s*(\d{1,3})", cl)
    if m:
        lvl = int(m.group(1))
        if lvl > 100 and str(lvl).startswith('2'):
            lvl = int(str(lvl)[1:])
        lvl = max(0, min(100, lvl))
        set_brightness(lvl)
        speak(f"Brightness at {lvl} percent.")
        return True

    m_inc_b = re.search(r"(?:increase brightness|brightness up|brighter)\s*(?:by)?\s*(\d{1,3})", cl)
    if m_inc_b:
        delta = int(m_inc_b.group(1))
        change_brightness(delta)
        speak(f"Brightness {get_brightness()} percent.")
        return True

    m_dec_b = re.search(r"(?:decrease brightness|brightness down|dimmer|darker)\s*(?:by)?\s*(\d{1,3})", cl)
    if m_dec_b:
        delta = int(m_dec_b.group(1))
        change_brightness(-delta)
        speak(f"Brightness {get_brightness()} percent.")
        return True

    if "brightness up" in cl or "increase brightness" in cl or "brighter" in cl:
        change_brightness(+15)
        speak(f"Brightness {get_brightness()} percent.")
        return True
    if "brightness down" in cl or "decrease brightness" in cl or "dimmer" in cl or "darker" in cl:
        change_brightness(-15)
        speak(f"Brightness {get_brightness()} percent.")
        return True
    if "max brightness" in cl or "full brightness" in cl:
        set_brightness(100)
        speak("Brightness at max.")
        return True

    # ---------- MEDIA ----------
    if cl in ("pause", "resume", "play music", "pause music", "play pause"):
        if music_player and (music_player.is_playing or music_player.is_paused):
            music_player.toggle_pause()
        else:
            media_play_pause()
        return True
    if "pause the music" in cl or "pause music" in cl or cl == "pause":
        if music_player and music_player.is_playing:
            music_player.pause()
        else:
            media_play_pause()
        return True
    if "resume music" in cl or "resume" in cl and len(cl) < 20:
        if music_player and music_player.is_paused:
            music_player.resume()
        else:
            media_play_pause()
        return True
    has_next = any(w in cl for w in ["next", "skip"])
    has_prev = any(w in cl for w in ["previous", "prev", "last", "back"])
    has_media_target = any(w in cl for w in ["song", "track", "music", "video", "item", "episode"])

    if (has_next and has_media_target) or any(p in cl for p in ["next song", "next track", "skip song", "skip track", "next music", "next video", "skip video", "play next", "next one", "skip this", "skip one", "play next track", "play next video"]):
        if music_player and music_player.is_playing:
            music_player.next_track(speak)
        else:
            media_next()
            speak("Next track.")
        return True
    if (has_prev and has_media_target) or any(p in cl for p in ["previous song", "previous track", "last song", "go back song", "previous video", "prev track", "prev video", "go back", "play previous", "previous one", "play previous track", "play previous video"]):
        media_prev()
        speak("Previous track.")
        return True

    # ---------- WINDOW CONTROL ----------
    if cl in ("minimize", "minimise", "minimize window"):
        minimize_active()
        return True
    if cl in ("maximize", "maximise", "maximize window", "full screen", "fullscreen"):
        maximize_active()
        return True
    if cl in ("close window", "close this", "close tab"):
        close_active()
        return True
    if any(p in cl for p in ["minimize all", "minimise all", "show desktop", "hide all"]):
        minimize_all()
        speak("Showing desktop.")
        return True

    # "switch to chrome"  /  "go to word"  /  "focus notepad"
    m = re.match(r"(?:switch to|go to|focus on|focus|bring up)\s+(.+)", cl)
    if m:
        target = m.group(1).strip()
        if focus_window(target):
            speak(f"Switched to {target}.")
        else:
            try:
                from app_launcher import open_app
                if open_app(target, speak):
                    return True
            except Exception:
                pass
            speak(f"I couldn't find {target} open.")
        return True

    # ---------- SCREENSHOT ----------
    if "screenshot" in cl or "screen shot" in cl or "capture screen" in cl:
        p = take_screenshot()
        if p:
            speak("Screenshot saved to Pictures.")
        else:
            speak("I couldn't take a screenshot.")
        return True

    # ---------- MICROPHONE ----------
    if "mic" in cl or "microphone" in cl:
        if "mute" in cl:
            success, msg = mute_microphone_toggle(True)
            speak(msg)
            return True
        elif "unmute" in cl:
            success, msg = mute_microphone_toggle(False)
            speak(msg)
            return True
        elif "toggle" in cl or "switch" in cl:
            success, msg = mute_microphone_toggle()
            speak(msg)
            return True

    # ---------- SLEEP ----------
    if any(k in cl for k in ["sleep pc", "sleep computer", "put pc to sleep", "put computer to sleep", "suspend pc"]):
        speak("Going to sleep now.")
        sleep_pc()
        return True

    # ---------- CLOSE / FORCE CLOSE APP ----------
    m = re.match(r"(?:close\s+app|kill|force\s+close|terminate|close)\s+(.+)", cl)
    if m:
        target = m.group(1).strip()
        success, msg = kill_process(target)
        if success:
            speak(msg)
            return True
        # If not successful (e.g. app wasn't found), don't return True so it can fallback to other handlers like closing windows or general LLM
        else:
            pass

    # ---------- VIRTUAL DESKTOPS ----------
    if "desktop" in cl:
        if any(k in cl for k in ["new", "create", "add"]):
            success, msg = handle_virtual_desktop("create")
            speak(msg)
            return True
        elif "next" in cl:
            success, msg = handle_virtual_desktop("next")
            speak(msg)
            return True
        elif any(k in cl for k in ["prev", "previous"]):
            success, msg = handle_virtual_desktop("prev")
            speak(msg)
            return True
        elif any(k in cl for k in ["close", "delete", "remove"]):
            success, msg = handle_virtual_desktop("close")
            speak(msg)
            return True

    # ---------- RESOURCE HOGS ----------
    if any(k in cl for k in ["why is my pc slow", "what is using cpu", "cpu usage hog", "what is using ram", "what is using memory", "which app is using"]):
        speak("Scanning your system resources...")
        msg = get_resource_hogs()
        speak(msg)
        return True

    return False
