"""
app_launcher.py — Fast Windows application launcher for Luna.
Handles:
  • Built-in Windows apps (Paint, Calculator, Notepad, File Explorer, etc.)
  • Microsoft Office (Word, Excel, PowerPoint, Outlook, OneNote)
  • UWP / Store apps (Settings, Photos, Camera, Mail, Calendar)
  • Installed programs (Chrome, Photoshop, VS Code, Spotify, Discord, etc.)
  • Fuzzy matching so "open photo shop" == "photoshop"
  • Auto-discovery from Start Menu as fallback
  • Closing apps:  "close chrome", "quit spotify"
"""

import os
import subprocess
import glob
import difflib
import shutil

# ------------------------------------------------------------------
# 1) KNOWN APPS  —  fastest path (direct command / executable)
# ------------------------------------------------------------------
# For UWP / Store apps we use:   explorer.exe shell:AppsFolder\<AUMID>
# For classic apps we use:       the .exe name (works because it's in PATH)
# For Office we use:             the short command (winword, excel, powerpnt)
KNOWN_APPS = {
    # --- Windows built-ins ---
    "notepad":          {"cmd": "notepad.exe"},
    "calculator":       {"cmd": "calc.exe"},
    "calc":             {"cmd": "calc.exe"},
    "paint":            {"cmd": "mspaint.exe"},
    "ms paint":         {"cmd": "mspaint.exe"},
    "microsoft paint":  {"cmd": "mspaint.exe"},
    "paint 3d":         {"cmd": "shell:AppsFolder\\Microsoft.MSPaint_8wekyb3d8bbwe!Microsoft.MSPaint"},
    "wordpad":          {"cmd": "write.exe"},
    "snipping tool":    {"cmd": "snippingtool.exe"},
    "snip":             {"cmd": "explorer.exe shell:AppsFolder\\Microsoft.ScreenSketch_8wekyb3d8bbwe!App"},
    "screen sketch":    {"cmd": "explorer.exe shell:AppsFolder\\Microsoft.ScreenSketch_8wekyb3d8bbwe!App"},
    "file explorer":    {"cmd": "explorer.exe"},
    "files":            {"cmd": "explorer.exe"},
    "explorer":         {"cmd": "explorer.exe"},
    "this pc":          {"cmd": "explorer.exe ,"},
    "my computer":      {"cmd": "explorer.exe ,"},
    "downloads":        {"cmd": ["explorer.exe", os.path.expanduser("~\\Downloads")]},
    "documents":        {"cmd": ["explorer.exe", os.path.expanduser("~\\Documents")]},
    "desktop":          {"cmd": ["explorer.exe", os.path.expanduser("~\\Desktop")]},
    "pictures":         {"cmd": ["explorer.exe", os.path.expanduser("~\\Pictures")]},
    "videos":           {"cmd": ["explorer.exe", os.path.expanduser("~\\Videos")]},
    "music":            {"cmd": ["explorer.exe", os.path.expanduser("~\\Music")]},
    "control panel":    {"cmd": "control.exe"},
    "task manager":     {"cmd": "taskmgr.exe"},
    "cmd":              {"cmd": "cmd.exe"},
    "command prompt":   {"cmd": "cmd.exe"},
    "powershell":       {"cmd": "powershell.exe"},
    "terminal":         {"cmd": "wt.exe"},              # Windows Terminal
    "windows terminal": {"cmd": "wt.exe"},
    "run":              {"cmd": "explorer.exe shell:::{2559a1f3-21d7-11d4-bdaf-00c04f60b9f0}"},
    "registry editor":  {"cmd": "regedit.exe"},
    "device manager":   {"cmd": "devmgmt.msc"},
    "disk management":  {"cmd": "diskmgmt.msc"},
    "services":         {"cmd": "services.msc"},
    "event viewer":     {"cmd": "eventvwr.msc"},
    "magnifier":        {"cmd": "magnify.exe"},
    "on screen keyboard":{"cmd": "osk.exe"},
    "character map":    {"cmd": "charmap.exe"},
    "sticky notes":     {"cmd": "explorer.exe shell:AppsFolder\\Microsoft.MicrosoftStickyNotes_8wekyb3d8bbwe!App"},
    "nvidia control panel": {"search": "nvcplui.exe"},
    "nvidia":               {"search": "nvcplui.exe"},
    "geforce experience":   {"search": "NVIDIA GeForce Experience.exe"},
    "defender":             {"cmd": "explorer.exe windowsdefender:"},
    "windows defender":     {"cmd": "explorer.exe windowsdefender:"},
    "windows security":     {"cmd": "explorer.exe windowsdefender:"},
    "resource monitor":     {"cmd": "resmon.exe"},
    "performance monitor":  {"cmd": "perfmon.exe"},
    "system information":   {"cmd": "msinfo32.exe"},
    "directx diagnostic":   {"cmd": "dxdiag.exe"},
    "dxdiag":               {"cmd": "dxdiag.exe"},
    "disk cleanup":         {"cmd": "cleanmgr.exe"},
    "task scheduler":       {"cmd": "taskschd.msc"},
    "windows firewall":     {"cmd": "wf.msc"},
    "windows update":       {"cmd": "explorer.exe ms-settings:windowsupdate"},
    "sound settings":       {"cmd": "explorer.exe ms-settings:sound"},
    "display settings":     {"cmd": "explorer.exe ms-settings:display"},
    "bluetooth settings":   {"cmd": "explorer.exe ms-settings:bluetooth"},

    # --- UWP / Store apps ---
    "settings":         {"cmd": "ms-settings:", "exe_name": "SystemSettings.exe"},
    "windows settings": {"cmd": "ms-settings:", "exe_name": "SystemSettings.exe"},
    "photos":           {"cmd": "explorer.exe shell:AppsFolder\\Microsoft.Windows.Photos_8wekyb3d8bbwe!App", "exe_name": "Microsoft.Photos.exe"},
    "camera":           {"cmd": "explorer.exe shell:AppsFolder\\Microsoft.WindowsCamera_8wekyb3d8bbwe!App", "exe_name": "WindowsCamera.exe"},
    "mail":             {"cmd": "explorer.exe shell:AppsFolder\\microsoft.windowscommunicationsapps_8wekyb3d8bbwe!microsoft.windowslive.mail", "exe_name": "HxMail.exe"},
    "calendar":         {"cmd": "explorer.exe shell:AppsFolder\\microsoft.windowscommunicationsapps_8wekyb3d8bbwe!microsoft.windowslive.calendar", "exe_name": "HxCalendarAppImm.exe"},
    "weather":          {"cmd": "explorer.exe shell:AppsFolder\\Microsoft.BingWeather_8wekyb3d8bbwe!App", "exe_name": "Microsoft.BingWeather.exe"},
    "calculator app":   {"cmd": "explorer.exe shell:AppsFolder\\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App", "exe_name": "CalculatorApp.exe"},
    "clock":            {"cmd": "explorer.exe shell:AppsFolder\\Microsoft.WindowsAlarms_8wekyb3d8bbwe!App", "exe_name": "Time.exe"},
    "alarms":           {"cmd": "explorer.exe shell:AppsFolder\\Microsoft.WindowsAlarms_8wekyb3d8bbwe!App", "exe_name": "Time.exe"},
    "xbox":             {"cmd": "explorer.exe shell:AppsFolder\\Microsoft.GamingApp_8wekyb3d8bbwe!Microsoft.Xbox.App", "exe_name": "XboxApp.exe"},
    "microsoft store":  {"cmd": "ms-windows-store:", "exe_name": "WinStore.App.exe"},
    "store":            {"cmd": "ms-windows-store:", "exe_name": "WinStore.App.exe"},
    "edge":             {"cmd": "msedge.exe"},
    "microsoft edge":   {"cmd": "msedge.exe"},

    # --- Microsoft Office ---
    "word":             {"search": "WINWORD.EXE"},
    "ms word":          {"search": "WINWORD.EXE"},
    "microsoft word":   {"search": "WINWORD.EXE"},
    "excel":            {"search": "EXCEL.EXE"},
    "ms excel":         {"search": "EXCEL.EXE"},
    "microsoft excel":  {"search": "EXCEL.EXE"},
    "powerpoint":       {"search": "POWERPNT.EXE"},
    "ms powerpoint":    {"search": "POWERPNT.EXE"},
    "ppt":              {"search": "POWERPNT.EXE"},
    "outlook":          {"search": "OUTLOOK.EXE"},
    "onenote":          {"search": "ONENOTE.EXE"},
    "access":           {"search": "MSACCESS.EXE"},
    "teams":            {"cmd": "ms-teams:"},
    "microsoft teams":  {"cmd": "ms-teams:"},

    # --- Popular third-party apps (resolved via PATH or search) ---
    "chrome":           {"search": "chrome.exe"},
    "google chrome":    {"search": "chrome.exe"},
    "firefox":          {"search": "firefox.exe"},
    "brave":            {"search": "brave.exe"},
    "opera":            {"search": "opera.exe"},
    "spotify":          {"search": "Spotify.exe"},
    "discord":          {"search": "Discord.exe"},
    "whatsapp":         {"search": "WhatsApp.exe"},
    "telegram":         {"search": "Telegram.exe"},
    "slack":            {"search": "slack.exe"},
    "zoom":             {"search": "Zoom.exe"},
    "vlc":              {"search": "vlc.exe"},
    "obs":              {"search": "obs64.exe"},
    "obs studio":       {"search": "obs64.exe"},
    "steam":            {"search": "Steam.exe"},
    "epic games":       {"search": "EpicGamesLauncher.exe"},
    "valorant":         {"search": "Valorant.exe"},

    # --- Dev / creative tools ---
    "vs code":          {"search": "Code.exe"},
    "visual studio code":{"search":"Code.exe"},
    "vscode":           {"search": "Code.exe"},
    "code":             {"search": "Code.exe"},
    "visual studio":    {"search": "devenv.exe"},
    "android studio":   {"search": "studio64.exe"},
    "pycharm":          {"search": "pycharm64.exe"},
    "intellij":         {"search": "idea64.exe"},
    "sublime text":     {"search": "sublime_text.exe"},
    "notepad plus plus":{"search": "notepad++.exe"},
    "notepad++":        {"search": "notepad++.exe"},
    "git bash":         {"search": "git-bash.exe"},
    "docker":           {"search": "Docker Desktop.exe"},
    "postman":          {"search": "Postman.exe"},
    "figma":            {"search": "Figma.exe"},

    # --- Adobe suite ---
    "photoshop":        {"search": "Photoshop.exe"},
    "ps":               {"search": "Photoshop.exe"},
    "illustrator":      {"search": "Illustrator.exe"},
    "premiere":         {"search": "Adobe Premiere Pro.exe"},
    "premiere pro":     {"search": "Adobe Premiere Pro.exe"},
    "after effects":    {"search": "AfterFX.exe"},
    "lightroom":        {"search": "Lightroom.exe"},
    "acrobat":          {"search": "Acrobat.exe"},
    "adobe reader":     {"search": "AcroRd32.exe"},
}

# ------------------------------------------------------------------
# 2)  Helpers — find an .exe anywhere on the system
# ------------------------------------------------------------------
_SEARCH_ROOTS = [
    os.environ.get("ProgramFiles", r"C:\Program Files"),
    os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
    os.path.expandvars(r"%LOCALAPPDATA%"),
    os.path.expandvars(r"%APPDATA%"),
    os.path.expandvars(r"%LOCALAPPDATA%\Programs"),
]

_exe_cache: dict[str, str] = {}

def _find_executable(exe_name: str) -> str | None:
    """Locate an .exe by name. Cached. Checks PATH first, then scans common install dirs."""
    key = exe_name.lower()
    if key in _exe_cache:
        return _exe_cache[key]

    # 1) PATH lookup
    found = shutil.which(exe_name)
    if found:
        _exe_cache[key] = found
        return found

    # 2) Recursive glob in known install roots (depth-limited via patterns)
    patterns = [
        os.path.join(r, sub, exe_name)
        for r in _SEARCH_ROOTS if r and os.path.isdir(r)
        for sub in ("*", "*/*", "*/*/*", "*/*/*/*")
    ]
    for p in patterns:
        hits = glob.glob(p)
        if hits:
            _exe_cache[key] = hits[0]
            return hits[0]

    # 3) Start-menu shortcut scan (resolves where the app really lives)
    start_menu_dirs = [
        os.path.expandvars(r"%ProgramData%\Microsoft\Windows\Start Menu\Programs"),
        os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"),
    ]
    target_stub = exe_name.lower().replace(".exe", "")
    for d in start_menu_dirs:
        if not os.path.isdir(d):
            continue
        for lnk in glob.glob(os.path.join(d, "**", "*.lnk"), recursive=True):
            if target_stub in os.path.basename(lnk).lower():
                _exe_cache[key] = lnk
                return lnk

    return None

# ------------------------------------------------------------------
# 3)  Fuzzy matching
# ------------------------------------------------------------------
import re

def _best_match(phrase: str, cutoff: float = 0.72) -> str | None:
    phrase = phrase.lower().strip()
    if phrase in KNOWN_APPS:
        return phrase
        
    # Match space-insensitive variations (e.g., "photo shop" -> "photoshop", "msword" -> "ms word")
    compact_phrase = phrase.replace(" ", "")
    for name in KNOWN_APPS:
        if name.replace(" ", "") == compact_phrase:
            return name
            
    # substring hit (using word boundaries to prevent 'gmail' matching 'mail')
    if len(phrase) >= 3:
        for name in KNOWN_APPS:
            if re.search(r'\b' + re.escape(name) + r'\b', phrase) or re.search(r'\b' + re.escape(phrase) + r'\b', name):
                return name
        # fuzzy
        match = difflib.get_close_matches(phrase, list(KNOWN_APPS.keys()), n=1, cutoff=cutoff)
        return match[0] if match else None
    return None

# ------------------------------------------------------------------
# 4)  PUBLIC:  open_app(phrase, speak)
# ------------------------------------------------------------------
def open_app(phrase: str, speak) -> bool:
    """Try to open a Windows app. Returns True if handled."""
    if os.name != "nt":
        return False
    phrase = phrase.lower().strip()
    if not phrase:
        return False

    match = _best_match(phrase)
    if not match:
        # Dynamic fallback: Search the start menu directly for ANY installed app
        start_menu_dirs = [
            os.path.expandvars(r"%ProgramData%\Microsoft\Windows\Start Menu\Programs"),
            os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"),
        ]
        phrase_clean = phrase.replace(".exe", "")
        for d in start_menu_dirs:
            if not os.path.isdir(d):
                continue
            for lnk in glob.glob(os.path.join(d, "**", "*.lnk"), recursive=True):
                # Check if the app name is in the shortcut filename (e.g. "Google Chrome.lnk")
                if len(phrase_clean) >= 3 and re.search(rf'\b{re.escape(phrase_clean)}\b', os.path.basename(lnk).lower()):
                    speak(f"Opening {phrase.title()}")
                    try:
                        os.startfile(lnk)
                    except Exception as e:
                        print(f"[AppLauncher] Failed to start {lnk}: {e}")
                        try:
                            subprocess.Popen(f'"{lnk}"', shell=True)
                        except Exception as e2:
                            print(f"[AppLauncher] Popen failed: {e2}")
                    return True
        return False                      # let caller fall through to website search

    entry = KNOWN_APPS[match]
    pretty = match.title()

    # --- Direct command path ---
    if "cmd" in entry:
        cmd = entry["cmd"]
        try:
            speak(f"Opening {pretty}")
            if isinstance(cmd, list):
                subprocess.Popen(cmd, shell=False)
            elif cmd.startswith(("ms-", "shell:", "http")):
                # URI protocols or shell paths — let Windows handle via `start`
                os.system(f'start "" "{cmd}"')
            elif cmd.startswith("explorer.exe shell:"):
                os.system(f'start "" {cmd}')
            else:
                # normal .exe — try startfile (fast) then fallback to Popen
                exe_part = cmd.split(" ")[0]
                try:
                    os.startfile(exe_part)
                except Exception:
                    subprocess.Popen(cmd, shell=True)
            return True
        except Exception as e:
            print(f"[AppLauncher] {pretty} failed via cmd: {e}")

    # --- Search the filesystem for the exe ---
    if "search" in entry:
        exe = _find_executable(entry["search"])
        if exe:
            speak(f"Opening {pretty}")
            try:
                os.startfile(exe)
            except Exception as e:
                print(f"[AppLauncher] startfile failed for {exe}: {e}")
                try:
                    subprocess.Popen(f'"{exe}"', shell=True)
                except Exception as e2:
                    print(f"[AppLauncher] Popen failed: {e2}")
            return True
        else:
            speak(f"I couldn't find {pretty} installed on this computer.")
            return True       # handled (even if it failed) — don't fall through

    return False

# ------------------------------------------------------------------
# 5)  PUBLIC:  close_app(phrase, speak)
# ------------------------------------------------------------------
def close_app(phrase: str, speak) -> bool:
    """Kill a running app by name.  Returns True if handled."""
    if os.name != "nt":
        return False
    phrase = phrase.lower().strip()
    match = _best_match(phrase)
    
    exe_name = None
    if match:
        entry = KNOWN_APPS[match]
        if "exe_name" in entry:
            exe_name = entry["exe_name"]
        elif "cmd" in entry and isinstance(entry["cmd"], str):
            first = entry["cmd"].split()[0]
            if first.lower().endswith(".exe"):
                exe_name = os.path.basename(first)
        if not exe_name and "search" in entry:
            exe_name = entry["search"]
    else:
        # Fallback: try clean phrase + .exe
        clean_phrase = re.sub(r"\b(close|quit|kill|stop|app|application|the)\b", "", phrase).strip()
        if clean_phrase:
            exe_name = clean_phrase if clean_phrase.endswith(".exe") else f"{clean_phrase}.exe"
            match = clean_phrase

    if not exe_name:
        speak(f"I can't close {phrase.title()}.")
        return True

    # Clean double extensions
    if exe_name.lower().endswith(".exe.exe"):
        exe_name = exe_name[:-4]

    try:
        r = subprocess.run(
            ["taskkill", "/F", "/IM", exe_name],
            capture_output=True, text=True, timeout=5
        )
        if r.returncode == 0:
            speak(f"Closed {match.title()}.")
            return True
        else:
            # If not found or not running, try without the .exe extension
            if "not found" in r.stderr.lower() or "not running" in r.stderr.lower():
                no_ext = exe_name[:-4] if exe_name.lower().endswith(".exe") else exe_name
                r2 = subprocess.run(
                    ["taskkill", "/F", "/IM", no_ext],
                    capture_output=True, text=True, timeout=5
                )
                if r2.returncode == 0:
                    speak(f"Closed {match.title()}.")
                    return True
            speak(f"{match.title()} wasn't running.")
    except Exception as e:
        print(f"[AppLauncher] close failed: {e}")
        speak(f"I couldn't close {match.title()}.")
    return True
