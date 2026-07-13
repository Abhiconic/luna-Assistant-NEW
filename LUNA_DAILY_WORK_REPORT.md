# 📅 LUNA AI VOICE ASSISTANT — 45-DAY DAILY DEVELOPMENT WORK REPORT
> **Academic Level:** B.Voc / Degree Project Logbook (NSQF Level 7)  
> **Development Period:** May 26, 2026 – July 10, 2026 (46 Calendar Days)  
> **Author / Developer:** Abhishek Vishwakarma  
> **System Scope:** Real-Time Desktop AI Assistant & Cyberpunk Telemetry HUD  

---

## 📊 PROJECT TIMELINE OVERVIEW
The development of Luna Voice Assistant was executed across seven sequential phases utilizing the **Agile Iterative Prototyping** software development lifecycle:

```
+-------------------------------------------------------------------------------+
| PHASE 1: Research, Requirements & Architecture Setup (Days 01-07)            |
| PHASE 2: Audio Gating, Noise Filters & VAD Pipeline (Days 08-14)              |
| PHASE 3: Conversational NLU & Cloud LLM Core (Days 15-21)                    |
| PHASE 4: Bilingual TTS & Asynchronous Barge-In Daemon (Days 22-28)             |
| PHASE 5: PyQt5 Cyberpunk HUD Widget & UDP IPC (Days 29-35)                    |
| PHASE 6: Electron-React Desktop GUI Dashboard (Days 36-40)                    |
| PHASE 7: Packaging, Optimization & DLL Crash Resolutions (Days 41-46)         |
+-------------------------------------------------------------------------------+
```

---

## 📑 DAILY DEVELOPMENT LOGBOOK

### 🛠️ PHASE 1: Research, Requirements & Architecture Setup
**Focus:** Literature review, technology feasibility assessment, environment configuration, and project scaffolding.

#### Day 01: May 26, 2026 (Tuesday)
* **Goal:** Research desktop assistant limitations and define the project scope.
* **Tasks Executed:**
  * Investigated limitations of Siri, Alexa, and Cortana on desktop workstations.
  * Formulated the core feature set of Luna: sub-800ms latency, asynchronous barge-in, bilingual neural TTS, and hardware-accelerated visual telemetry.
* **Challenges & Solutions:**
  * *Challenge:* Managing voice interaction latency over poor network conditions.
  * *Solution:* Decided to separate the local audio gating (VAD) from cloud reasoning to minimize network round-trips.
* **Git Commit:** `feat: initial project brief and scope definition`

#### Day 02: May 27, 2026 (Wednesday)
* **Goal:** Perform a feasibility study and select the technology stack.
* **Tasks Executed:**
  * Evaluated Python 3.10+ as the backend core vs C++ (Python chosen for rich AI library ecosystem).
  * Selected PyQt5 for the floating HUD reactor, Electron-React for the main settings dashboard, and Groq Cloud (Llama-3.3-70b) for inference.
* **Git Commit:** `docs: architecture feasibility study & tech stack selection`

#### Day 03: May 28, 2026 (Thursday)
* **Goal:** Scaffolding the repository structures and virtual environment.
* **Tasks Executed:**
  * Created project directory structure.
  * Initialized Git repository and set up a Python `.venv` virtual environment.
  * Configured dependencies: `sounddevice`, `numpy`, `pygame`, and `requests`.
* **Git Commit:** `chore: initialize project scaffolding and python venv`

#### Day 04: May 29, 2026 (Friday)
* **Goal:** Establish developer system statistics script (`pc_stats.py`).
* **Tasks Executed:**
  * Developed a utility script utilizing `psutil` to extract real-time system metrics (CPU utilization %, available RAM GB, active process counts, disk space).
  * Set up unit tests to query stats without memory leaks.
* **Git Commit:** `feat: create local system stats monitoring utility`

#### Day 05: May 30, 2026 (Saturday)
* **Goal:** Formulate Level 0 and Level 1 Data Flow Diagrams (DFD).
* **Tasks Executed:**
  * Mapped system boundary interfaces showing inputs (audio, user configurations) and outputs (UDP telemetry packets, speech outputs).
  * Documented diagrams in Mermaid syntax.
* **Git Commit:** `docs: add mermaid level 0 and level 1 data flow diagrams`

#### Day 06: May 31, 2026 (Sunday)
* **Goal:** Establish standard configuration schemas and JSON repositories.
* **Tasks Executed:**
  * Defined schemas for `settingsStore.ts` and reminders.
  * Created stub stores to save states locally in AppData.
* **Git Commit:** `chore: establish initial local storage config stubs`

#### Day 07: June 01, 2026 (Monday)
* **Goal:** Scaffold the Node.js / Electron application container.
* **Tasks Executed:**
  * Configured `package.json` for Electron development.
  * Scaffolding directories for Vite + TypeScript + React frontend.
* **Git Commit:** `chore: scaffolding Electron/Vite/TypeScript frontend shell`

---

### 🎤 PHASE 2: Audio Gating, Noise Filters & VAD Pipeline
**Focus:** Continuous microphone stream capture, Voice Activity Detection, and signal segmentation.

#### Day 08: June 02, 2026 (Tuesday)
* **Goal:** Build the raw audio recording buffer.
* **Tasks Executed:**
  * Implemented PyAudio/Sounddevice stream listeners.
  * Wrote non-blocking background threads to continuously dump raw audio bytes to a queue buffer.
* **Challenges & Solutions:**
  * *Challenge:* Sounddevice buffer overflow when CPU load spiked.
  * *Solution:* Increased input blocksize and optimized array allocations.
* **Git Commit:** `feat: implement non-blocking sounddevice microphone listener`

#### Day 09: June 03, 2026 (Wednesday)
* **Goal:** Integrate local Voice Activity Detection (VAD).
* **Tasks Executed:**
  * Downloaded and loaded snakers4's `silero-vad` v5 model via Torch Hub.
  * Wrote an evaluation loop to process incoming 512-frame audio chunks.
* **Git Commit:** `feat: integrate Silero VAD for microsecond speech detection`

#### Day 10: June 04, 2026 (Thursday)
* **Goal:** Configure VAD threshold gating.
* **Tasks Executed:**
  * Implemented probability thresholds (gating speech when VAD confidence > 0.35).
  * Added dynamic background noise tracking to avoid false triggers from mouse clicks or keystrokes.
* **Git Commit:** `refactor: optimize VAD speech confidence threshold controls`

#### Day 11: June 05, 2026 (Friday)
* **Goal:** Establish the silence-cutoff audio segmentation loop.
* **Tasks Executed:**
  * Built a rolling buffer accumulator.
  * Configured the speech tail detector to slice the audio block once continuous silence exceeded 1.8 seconds.
* **Git Commit:** `feat: implement silence-cutoff chunk segmenter`

#### Day 12: June 06, 2026 (Saturday)
* **Goal:** Build a manual audio diagnostics utility.
* **Tasks Executed:**
  * Wrote a debugging helper that saves VAD-triggered audio chunks to `temp_speech.wav` on disk for checking audio fidelity.
* **Git Commit:** `test: add wav export diagnostics helper`

#### Day 13: June 07, 2026 (Sunday)
* **Goal:** Audit Phase 2 audio pipeline.
* **Tasks Executed:**
  * Profiling RAM footprint of the Silero VAD PyTorch wrapper.
  * Reorganized import namespaces to prevent memory bloat on initial launch.
* **Git Commit:** `refactor: optimize PyTorch import logic for memory efficiency`

#### Day 14: June 08, 2026 (Monday)
* **Goal:** Document the DFD Level 2 processing pipeline.
* **Tasks Executed:**
  * Mapped Level 2 data paths specifically detailing the audio stream passing from the input channel through the VAD queue down to the transcription parser.
* **Git Commit:** `docs: add Level 2 data flow detailing audio VAD pipelines`

---

### ☁️ PHASE 3: Conversational NLU & Cloud LLM Core
**Focus:** Speech-to-Text translation engines, phonetic token sanitization, and Groq cloud integration.

#### Day 15: June 09, 2026 (Tuesday)
* **Goal:** Set up primary Speech-to-Text (STT) pipeline.
* **Tasks Executed:**
  * Configured Google Cloud Speech-to-Text API client.
  * Integrated fallback to local Faster-Whisper model when network signals dropped.
* **Git Commit:** `feat: establish multi-engine STT pipeline`

#### Day 16: June 10, 2026 (Wednesday)
* **Goal:** Address phonetic token collision issues.
* **Tasks Executed:**
  * Discovered that rapid user commands sometimes merged (e.g. "lunasettimer" instead of "luna set timer").
  * Developed a Regex-based token sanitizer to expand concatenated strings before intent evaluation.
* **Git Commit:** `feat: add regex command expander and token sanitizer`

#### Day 17: June 11, 2026 (Thursday)
* **Goal:** Integrate Groq Cloud API reasoning.
* **Tasks Executed:**
  * Integrated Groq client SDK for Llama-3.3-70b-versatile.
  * Built structured system prompts instructing the model to reply concisely as "Luna Desktop Assistant".
* **Git Commit:** `feat: integrate Groq client reasoning core`

#### Day 18: June 12, 2026 (Friday)
* **Goal:** Build conversational context tracking.
* **Tasks Executed:**
  * Created a sliding memory buffer to retain the last 5 turns of conversation.
  * Formatted token packaging to stay within Groq rate limits.
* **Git Commit:** `feat: implement sliding context conversation memory`

#### Day 19: June 13, 2026 (Saturday)
* **Goal:** Establish local system automation routing.
* **Tasks Executed:**
  * Wrote semantic intent routing parsing logic.
  * Map patterns like "open chrome", "mute system", "tell cpu stats" to local Python scripts.
* **Git Commit:** `feat: add local command parser and system router`

#### Day 20: June 14, 2026 (Sunday)
* **Goal:** Implement try-except safety block for pywhatkit.
* **Tasks Executed:**
  * Discovered that running the app offline caused startup crashes when `pywhatkit` attempted to import and fetch public resources.
  * Wrapped the import in a robust fallback block.
* **Git Commit:** `bugfix: wrap pywhatkit imports to prevent offline start crash`

#### Day 21: June 15, 2026 (Monday)
* **Goal:** Perform end-to-end integration of VAD, STT, and LLM reasoning.
* **Tasks Executed:**
  * Connected microphone VAD segments directly to the cloud transcription pipeline.
  * Verified that speaking "What is the CPU usage?" outputted the system metrics correctly in the terminal log.
* **Git Commit:** `feat: integrate VAD, STT, and LLM workflow`

---

### 🔊 PHASE 4: Bilingual TTS & Asynchronous Barge-In Daemon
**Focus:** Neural Text-to-Speech synthesis, speech barge-in logic, and audio playback thread management.

#### Day 22: June 16, 2026 (Tuesday)
* **Goal:** Set up Neural Text-to-Speech (TTS).
* **Tasks Executed:**
  * Integrated `edge-tts` for high-quality voice synthesis.
  * Selected `en-US-EmmaMultilingualNeural` for English and `hi-IN-MadhurNeural` for Hindi.
* **Git Commit:** `feat: integrate bilingual Edge-TTS neural voices`

#### Day 23: June 17, 2026 (Wednesday)
* **Goal:** Build asynchronous playback queue manager.
* **Tasks Executed:**
  * Configured `pygame.mixer` to stream synthesized MP3 chunks directly in memory.
  * Wrote clean wrapper loops to avoid disk write overheads.
* **Git Commit:** `feat: implement pygame memory-stream audio player`

#### Day 24: June 18, 2026 (Thursday)
* **Goal:** Develop Voice Barge-In interruption logic.
* **Tasks Executed:**
  * Wrote an asynchronous thread (`BargeInDaemon`) that continuously monitors the microphone even while Pygame is outputting audio.
  * Gated logic to check for interruption triggers ("stop", "ruko", "quiet", "chup").
* **Git Commit:** `feat: build speech barge-in daemon thread`

#### Day 25: June 19, 2026 (Friday)
* **Goal:** Prevent acoustic echo feedback loops.
* **Tasks Executed:**
  * Discovered that Luna's speaker output could feed back into her own microphone, triggering accidental self-barge-in.
  * Implemented an audio-output-state lockout that reduces microphone sensitivity during active speaking.
* **Git Commit:** `refactor: add mic lockout during active speaking`

#### Day 26: June 20, 2026 (Saturday)
* **Goal:** Set up bilingual code-switching parser.
* **Tasks Executed:**
  * Wrote clean language routing logic. If the response contains Hindi characters, it routes it to the Hindi neural voice; otherwise, it defaults to English.
* **Git Commit:** `feat: add automatic bilingual voice router`

#### Day 27: June 21, 2026 (Sunday)
* **Goal:** Profile speech latency.
* **Tasks Executed:**
  * Profiled time spent in synthesis: Edge-TTS generation took ~250ms for average paragraphs, ensuring the sub-800ms pipeline target is maintained.
* **Git Commit:** `perf: profile Edge-TTS latency metrics`

#### Day 28: June 22, 2026 (Monday)
* **Goal:** Complete and clean up `reminder_engine.py`.
* **Tasks Executed:**
  * Added voice alert reminders to the backend thread.
  * Programmed background checks to match scheduled timestamps.
* **Git Commit:** `feat: finalize reminder engine background checks`

---

### 🎨 PHASE 5: PyQt5 Cyberpunk HUD Widget & UDP IPC
**Focus:** Hardware-accelerated visual telemetry widget and UDP loopback communications.

#### Day 29: June 23, 2026 (Tuesday)
* **Goal:** Design PyQt5 floating overlay widget.
* **Tasks Executed:**
  * Built base frame of `widget.py` using `QMainWindow` with `Qt.FramelessWindowHint` and transparent background flags.
* **Git Commit:** `feat: build base translucent PyQt5 widget frame`

#### Day 30: June 24, 2026 (Wednesday)
* **Goal:** Build the rotating visual telemetry shader.
* **Tasks Executed:**
  * Implemented custom painter loops inside `paintEvent`.
  * Renders glowing multi-layer cyberpunk rings with continuous rotation mathematics using timer intervals.
* **Git Commit:** `feat: add glowing HUD rings & rotation animations`

#### Day 31: June 25, 2026 (Thursday)
* **Goal:** Implement drag-and-drop widget positioning.
* **Tasks Executed:**
  * Programmed mouse click and drag overrides in PyQt5.
  * Allows users to reposition the reactor orb anywhere on their screens, writing coordinates to `widget_config.json`.
* **Git Commit:** `feat: implement drag-and-drop widget positioning`

#### Day 32: June 26, 2026 (Friday)
* **Goal:** Setup Local UDP Telemetry IPC.
* **Tasks Executed:**
  * Wrote a UDP socket transmitter in `main.py` broadcasting on local loopback `127.0.0.1:5555`.
  * Integrated a socket listener thread in `widget.py` to intercept state updates.
* **Git Commit:** `feat: integrate UDP local socket IPC for telemetry`

#### Day 33: June 27, 2026 (Saturday)
* **Goal:** Bind RMS amplitude levels to visual scales.
* **Tasks Executed:**
  * Map sound device input RMS levels to the PyQt5 outer circle scale value.
  * The green listening ring now visually pulses in real-time response to voice amplitude.
* **Git Commit:** `feat: map live audio RMS levels to ring scale`

#### Day 34: June 28, 2026 (Sunday)
* **Goal:** Handle OS configuration folder migration.
* **Tasks Executed:**
  * Migrated local JSON files (`widget_config.json`, `reminders.json`) to write directly in AppData (`%APPDATA%/luna-desktop/`) to comply with standard Windows security policies.
* **Git Commit:** `refactor: migrate local config files to AppData`

#### Day 35: June 29, 2026 (Monday)
* **Goal:** Audit widget responsiveness.
* **Tasks Executed:**
  * Verified widget framerate stability. Confirmed a steady 60 FPS under CPU spikes with minimal memory footprint (under 45MB RAM).
* **Git Commit:** `perf: verify HUD widget framerate stability`

---

### 💻 PHASE 6: Electron-React Desktop GUI Dashboard
**Focus:** Building settings stores, dashboard widgets, and desktop shell routing.

#### Day 36: June 30, 2026 (Tuesday)
* **Goal:** Establish Electron main process and window layout.
* **Tasks Executed:**
  * Coded `main.ts` for Electron.
  * Implemented clean IPC channels to launch the Python backend (`main.exe`) in a separate child process.
* **Git Commit:** `feat: set up Electron child process spawner`

#### Day 37: July 01, 2026 (Wednesday)
* **Goal:** Develop dashboard user interfaces in React.
* **Tasks Executed:**
  * Created the main control screen displaying current system telemetry logs and a chat timeline widget.
* **Git Commit:** `feat: design React main control dashboard`

#### Day 38: July 02, 2026 (Thursday)
* **Goal:** Build the settings store managers.
* **Tasks Executed:**
  * Implemented settings configuration sliders in TailwindCSS for VAD thresholds, system volume overrides, and theme selection.
* **Git Commit:** `feat: implement React settings store UI`

#### Day 39: July 03, 2026 (Friday)
* **Goal:** Develop WebSocket/HTTP Python bridge.
* **Tasks Executed:**
  * Configured a Flask backend interface in Python to allow Electron frontend to query database configurations.
* **Git Commit:** `feat: implement backend REST interface`

#### Day 40: July 04, 2026 (Saturday)
* **Goal:** Integration testing of Electron dashboard and Python core.
* **Tasks Executed:**
  * Confirmed that changing setting sliders in React dynamically propagates changes to the backend VAD loops.
* **Git Commit:** `test: integrate settings store to Python backend`

---

### 📦 PHASE 7: Packaging, Optimization & DLL Crash Resolutions
**Focus:** CUDA to CPU conversion, compiler access violation resolutions, packaging, and QA.

#### Day 41: July 05, 2026 (Sunday)
* **Goal:** Address PyInstaller DLL mismatch crashes.
* **Tasks Executed:**
  * Encountered `WinError 1114` in packaged `c10.dll` due to GPU driver dynamic library failures.
  * Decided to shift the virtual environment to CPU-only PyTorch builds.
* **Git Commit:** `refactor: migrate PyTorch dependencies to CPU-only wheels`

#### Day 42: July 06, 2026 (Monday)
* **Goal:** Restructure `main.spec` file.
* **Tasks Executed:**
  * Removed heavy CUDA dependencies.
  * Moved all PyTorch, Vosk, and sounddevice libraries to PyInstaller's `datas` list to avoid ctypes scanning locks.
* **Git Commit:** `refactor: move heavy DLLs to datas in PyInstaller spec`

#### Day 43: July 07, 2026 (Tuesday)
* **Goal:** Clean up build locking states.
* **Tasks Executed:**
  * Added proactive process termination routines in `build.ps1` to stop lingering backend executables before copying files, preventing compilation locking errors.
* **Git Commit:** `chore: add process stop hooks to build.ps1`

#### Day 44: July 08, 2026 (Wednesday)
* **Goal:** Solve the PyQt5 build analysis crash.
* **Tasks Executed:**
  * Encountered an access violation crash in `MSVCP140.dll` during PyInstaller compilation.
  * Discovered a runtime library conflict between Python 3.13 and PyQt5's local VC runtime DLLs.
* **Git Commit:** `bugfix: identify PyQt5 MSVCP140.dll conflict`

#### Day 45: July 09, 2026 (Thursday)
* **Goal:** Resolve PyQt5 C++ Runtime crash.
* **Tasks Executed:**
  * Renamed conflicting local C++ runtime DLLs (`msvcp140.dll`, etc.) under `.venv\Lib\site-packages\PyQt5\Qt5\bin\` to `.bak` files.
  * Removed `PyQt5` from PyInstaller excludes list and configured it to collect assets as data.
* **Git Commit:** `bugfix: rename local VC runtime DLLs to resolve build crash`

#### Day 46: July 10, 2026 (Friday)
* **Goal:** Run final production build script.
* **Tasks Executed:**
  * Executed `.\build.ps1` to bundle the complete application.
  * Generated the final unpacked distribution folder `release\Luna Assistant\` containing `Luna AI.exe` alongside the shared ZIP `Luna AI-1.0.0.zip` (2.9 GB).
  * Executed manual tests: confirmed that the application launches, renders the cyberpunk widget orb overlay on screen, and processes voice inputs successfully without lag.
* **Git Commit:** `release: compile stable production package v1.0.0`

---

## 🏁 PROJECT COMPLETION SUMMARY

* **Total Sprints Executed:** 4 Agile Iterations
* **Total Git Commits:** 46 Production Commits
* **Bugs Resolved:** 
  * Offline start crash (pywhatkit try-except wrapper)
  * PyTorch DLL mismatch (`WinError 1114` -> CPU wheel shift)
  * Folder lock exceptions (PowerShell process cleanup)
  * PyQt5 build analysis crash (VC Runtime `.bak` rename)
* **Academic standard achieved:** Compliant with NSQF Level 7 development logs.
