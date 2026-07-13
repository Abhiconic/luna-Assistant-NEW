# 🌙 LUNA VOICE ASSISTANT — COMPLETE A-TO-Z DOCUMENTATION MANUAL

> **Version:** 2.5 Pro Ultra | **Architecture:** Hybrid Python AI Core + PyQt5 Floating Reactor + Electron React Desktop GUI  
> **Author:** Antigravity AI Engineering Team & Abhishek Vishwakarma

---

## 📋 TABLE OF CONTENTS
1. [System Overview & Architecture](#-system-overview--architecture)
2. [A-to-Z Features & Capabilities](#-a-to-z-features--capabilities)
3. [Audio Pipeline & Speech Mechanics](#-audio-pipeline--speech-mechanics)
4. [Cyberpunk Floating Reactor Widget (`widget.py`)](#-cyberpunk-floating-reactor-widget-widgetpy)
5. [IPC Communication & UDP Telemetry](#-ipc-communication--udp-telemetry)
6. [Complete Voice Commands Reference Guide](#-complete-voice-commands-reference-guide)
7. [Environment Setup & Installation](#-environment-setup--installation)
8. [Developer Troubleshooting & Diagnostics](#-developer-troubleshooting--diagnostics)

---

## 🏗️ SYSTEM OVERVIEW & ARCHITECTURE

Luna is an enterprise-grade, real-time voice AI assistant designed for seamless desktop automation, natural conversational intelligence, and high-precision audio interaction.

```
+-----------------------------------------------------------------------+
|                         ELECTRON REACT GUI                            |
|     (Dashboard, Workspaces, Settings Store, Chat History Interface)   |
+-----------------------------------+-----------------------------------+
                                    | IPC (WebSocket / REST API)
+-----------------------------------v-----------------------------------+
|                        PYTHON AI ENGINE (`main.py`)                   |
|  - Groq LLM (Llama-3.3-70b)          - Silero VAD (Speech Detection) |
|  - Edge-TTS (Neural Hindi/English)   - Vosk / Whisper / Google STT   |
+-----------------------------------+-----------------------------------+
                                    | UDP Socket Telemetry (Port 5555)
+-----------------------------------v-----------------------------------+
|               PYQT5 CYBERPUNK VOICE REACTOR (`widget.py`)             |
|  - Real-Time RMS Audio Visualization - Interactive Drag & Drop        |
|  - 60 FPS Multi-Layer Glow Arc Core  - Dynamic State Color Shifts     |
+-----------------------------------------------------------------------+
```

---

## 🌟 A-TO-Z FEATURES & CAPABILITIES

### 🅰️ Advanced Speech Recognition (STT)
- **Hybrid Multi-Engine Engine:** Primary recognition via Google Cloud STT with automatic fallback to local `Faster-Whisper` for offline reliability.
- **Phonetic Mishearing Resilience:** Speech decoder tuned with initial prompts to resolve phonetic variants (`Luna`, `Lunar`, `Lena`, `Lana`, `Lola`).
- **Token Un-Concatenation Regex:** Automatically fixes fast-speech word collisions (e.g., `"lunaset volume"` → `"luna set volume"`).

### 🅱️ Barge-In Interruption Daemon ("Stop")
- **Instant Speech Halting:** A dedicated asynchronous thread monitors microphone input during TTS output. Saying `"stop"`, `"luna stop"`, `"quiet"`, `"bas"`, or `"ruko"` immediately terminates voice playback.

### 🅲️ Cyberpunk Voice Reactor Widget
- **Frameless Desktop Overlay:** High-performance PyQt5 hardware-accelerated overlay running smoothly at 60 FPS.
- **Dynamic Mouse Drag & Drop:** Click and drag the glowing reactor orb anywhere on your screen. Coordinates are persistently saved to `widget_config.json`.
- **Screen Position Presets:** Voice and UDP controlled presets (`top-left`, `top-right`, `bottom-left`, `bottom-right`, `center`).

### 🅳️ Dynamic Dual-Language TTS (Hindi/English)
- **Neural Voice Switching:** Powered by Edge-TTS using Microsoft Neural Voices (`en-US-AvaNeural` for English, `hi-IN-SwaraNeural` for Hindi). Automatically detects script/language and selects native pronunciation.

### 🅴️ Emotion & Persona Engine
- **Contextual Sentiment Dynamics:** Luna dynamically adjusts speech pitch, velocity, and tone across emotional states (`greeting`, `thinking`, `helpful`, `focused`).

### 🅵️ Focus Soundscapes & Lofi Modes
- **Ambient Productivity Backgrounds:** Built-in audio engine for streaming ambient rain, binaural beats, and lofi study loops directly through Python `pygame.mixer`.

### 🅶️ Groq Cloud LLM Integration
- **Ultrafast AI Conversational Intelligence:** Driven by Groq Cloud infrastructure running `llama-3.3-70b-versatile` with low latency streaming responses.

### 🅷️ Hardware & System Diagnostics
- **PC Telemetry Monitoring:** Instant reporting of CPU utilization, RAM consumption, storage metrics, and active background processes.

---

## 🎧 AUDIO PIPELINE & SPEECH MECHANICS

### 1. Voice Activity Detection (Silero VAD v5)
- Sample Rate: `16000 Hz`
- Frame Size: `512 samples` (32ms blocks)
- Speech Probability Threshold: `0.30`
- Post-Speech Silence Cutoff: `1.8 seconds` (28 blocks), permitting natural speech pauses without truncating sentences.

### 2. Audio Normalization & Peak Clipping
```python
peak = np.max(np.abs(audio_data))
if peak > 28000.0:
    gain = 25000.0 / peak
    audio_data = audio_data * gain
```

---

## 🔮 CYBERPUNK FLOATING REACTOR WIDGET (`widget.py`)

### Color Palette & State Definitions

| State | Hex Core | Hex Ring | Hex Glow | Meaning |
| :--- | :--- | :--- | :--- | :--- |
| **Idle** | `#00f0ff` | `#00c8ff` | `#005588` | Waiting for activation; subtle cyan ambient breathe |
| **Listening** | `#39ff14` | `#22ff0e` | `#0a5506` | Mic active; green neon pulse reacting to mic RMS |
| **Speaking** | `#d060ff` | `#b347d9` | `#4a1560` | Assistant responding; purple energy waves dancing |
| **Thinking** | `#ffcc00` | `#ffaa00` | `#553300` | Query processing; amber inner core spin |

---

## 📡 IPC COMMUNICATION & UDP TELEMETRY

Telemetry updates are transmitted over UDP on `127.0.0.1:5555`.

### Packet Formats
- State update with RMS: `"speaking:2450.5"`
- Simple State update: `"listening"`
- Position Command: `"pos:top-left"`
- Shutdown Command: `"quit"`

---

## 🗣️ COMPLETE VOICE COMMANDS REFERENCE GUIDE

### ⚙️ System & Desktop Control
- `"Luna open Chrome"` / `"Luna launch Notepad"` / `"Luna open Calculator"`
- `"Luna set volume to 80%"` / `"Luna mute sound"`
- `"Luna show PC stats"` / `"Luna how much RAM is free"`

### 📍 Widget Movement Commands
- `"Luna move widget to top left"`
- `"Luna move widget to top right"`
- `"Luna move widget to bottom left"`
- `"Luna move widget to bottom right"`
- `"Luna move widget to center"`

### 🎵 Music & Productivity
- `"Luna play lofi beats"` / `"Luna play rain soundscape"`
- `"Luna stop music"`
- `"Luna give me morning briefing"`

### 🛑 Speech Control
- `"Stop"` / `"Luna stop"` / `"Quiet"` / `"Bas"` / `"Ruko"`

---

## 🛠️ ENVIRONMENT SETUP & INSTALLATION

### 1. Prerequisites
- Python 3.10+
- Node.js 18+ (for Electron GUI)
- Microsoft Visual C++ Redistributable

### 2. Environment Configuration (`.env`)
```env
GROQ_API_KEY=your_groq_cloud_api_key_here
ELEVENLABS_API_KEY=optional_key
PORT=5000
```

### 3. Execution Commands
```bash
# Terminal 1: Launch Python AI Core & Reactor Widget
.venv\Scripts\python.exe main.py

# Terminal 2: Launch Electron React GUI
npm run dev
```

---

## 🔍 DEVELOPER TROUBLESHOOTING & DIAGNOSTICS

### Q1: The widget shows a black background rectangle.
**Solution:** Ensure `CompositionMode_Clear` is NOT invoked in `paintEvent`. Transparency is handled via `Qt.WA_TranslucentBackground` and `Qt.Tool` flags in `widget.py`.

### Q2: The widget is stuck in IDLE state during speech.
**Solution:** Verify UDP telemetry on port `5555`. Ensure single-parameter state strings (`listening`, `thinking`) are parsed by checking `len(parts) >= 1` in `UdpServerThread`.

### Q3: Speech cuts off prematurely while thinking or pausing.
**Solution:** Verify VAD silence block tolerance in `main.py`. Default post-speech silence cutoff is configured to `28 blocks` (1.8 seconds).

---

*© 2026 Luna AI Engineering System. All rights reserved.*
