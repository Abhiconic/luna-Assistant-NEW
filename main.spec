# -*- mode: python ; coding: utf-8 -*-
"""
Luna AI — PyInstaller Build Spec
Bundles main.py + all local modules + vosk-model + templates + data files
into a single-directory executable that Electron spawns as a child process.
"""
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules
import os

# ── Collect heavy dependencies with all their data/binaries ──────────────────
datas = []
binaries = []
hiddenimports = []

# PyTorch (required for Silero VAD / faster-whisper)
tmp = collect_all('torch')
datas += tmp[0] + tmp[1]; hiddenimports += tmp[2]

tmp = collect_all('torchaudio')
datas += tmp[0] + tmp[1]; hiddenimports += tmp[2]

# Vosk (offline STT)
tmp = collect_all('vosk')
datas += tmp[0] + tmp[1]; hiddenimports += tmp[2]

# sounddevice (audio capture)
tmp = collect_all('sounddevice')
datas += tmp[0] + tmp[1]; hiddenimports += tmp[2]

# faster-whisper (local whisper STT engine)
tmp = collect_all('faster_whisper')
datas += tmp[0] + tmp[1]; hiddenimports += tmp[2]

# ctranslate2 (faster-whisper backend)
tmp = collect_all('ctranslate2')
datas += tmp[0] + tmp[1]; hiddenimports += tmp[2]

# edge-tts (text-to-speech)
tmp = collect_all('edge_tts')
datas += tmp[0] + tmp[1]; hiddenimports += tmp[2]

# pygame (audio playback)
tmp = collect_all('pygame')
datas += tmp[0] + tmp[1]; hiddenimports += tmp[2]

# Flask & CORS (dashboard server)
tmp = collect_all('flask')
datas += tmp[0] + tmp[1]; hiddenimports += tmp[2]

tmp = collect_all('flask_cors')
datas += tmp[0] + tmp[1]; hiddenimports += tmp[2]

# PyQt5 (required for widget)
tmp = collect_all('PyQt5')
datas += tmp[0] + tmp[1]; hiddenimports += tmp[2]

# ── Hidden imports that PyInstaller misses with lazy/conditional imports ──────
hiddenimports += [
    # Core third-party
    'groq',
    'dotenv',
    'requests',
    'numpy',
    'PIL',
    'PIL._tkinter_finder',
    'Pillow',
    'psutil',
    'pyautogui',
    'pyperclip',
    'pywhatkit',
    'speech_recognition',
    'tinytuya',

    # Local modules (some are imported lazily inside functions)
    'app_launcher',
    'automation_agent',
    'backend_server',
    'clipboard_manager',
    'dashboard',
    'email_handler',
    'file_manager',
    'luna_stt',
    'memory_manager',
    'music_player',
    'pc_stats',
    'productivity_game',
    'reminder_engine',
    'system_control',
    'web_search',
    'whatsapp_handler',
    'widget',

    # Standard library modules that can be missed
    'collections',
    'concurrent.futures',
    'queue',
    'asyncio',
    'socket',
    'subprocess',
    'atexit',
    'difflib',
    'shutil',
    'glob',
    'tempfile',
    'webbrowser',
    'ctypes',
    'platform',
    'http.server',
    'email.mime.text',
    'email.mime.multipart',
    'smtplib',

    # Werkzeug / Jinja2 (Flask internals)
    'werkzeug',
    'jinja2',
    'markupsafe',
]

# ── Data files: Vosk model, templates, config, etc. ──────────────────────────
# Format: (source_path, destination_in_bundle)
project_root = os.path.abspath('.')

datas += [
    (os.path.join(project_root, 'vosk-model'),       'vosk-model'),
    (os.path.join(project_root, 'templates'),         'templates'),
    (os.path.join(project_root, 'assets'),            'assets'),
    (os.path.join(project_root, '.env'),              '.'),
]

# Optional data files (only add if they exist)
for fname in ['voice_config.txt', 'widget_config.json', 'reminders.json']:
    fpath = os.path.join(project_root, fname)
    if os.path.exists(fpath):
        datas += [(fpath, '.')]

# Audio cache directory (create empty placeholder)
audio_cache = os.path.join(project_root, 'audio_cache')
if os.path.isdir(audio_cache):
    datas += [(audio_cache, 'audio_cache')]

# ── Analysis ─────────────────────────────────────────────────────────────────
a = Analysis(
    ['main.py'],
    pathex=[project_root],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=['hook-torch-dlls.py'],
    excludes=[
        'tkinter',
        'matplotlib',
        'scipy',
        'pandas',
        'IPython',
        'notebook',
        'jupyter',
        'test',
        'tests',
        'PyQt6',
        'PySide2',
        'PySide6',
        'wx',
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='main',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,          # No console window — Electron manages output via stdio
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(project_root, 'assets', 'icon.ico'),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='main',
)
