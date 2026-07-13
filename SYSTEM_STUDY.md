# SYSTEM STUDY REPORT — LUNA VOICE ASSISTANT

## 1. INTRODUCTION TO SYSTEM STUDY

System study is a detailed phase where the existing systems and operational workflows are thoroughly analyzed to understand their strengths, weaknesses, and functional limitations. The goal of this study for the Luna Voice Assistant is to define the operational boundary, identify technical challenges in existing voice processing applications, and propose a highly efficient hybrid voice assistant architecture.

Luna is designed as an intelligent, real-time, hybrid desktop voice assistant capable of handling multi-turn conversational AI queries, local system task execution, interactive visual telemetry rendering, and instant speech barge-in interruption.

---

## 2. PROBLEM IDENTIFICATION AND NEED FOR THE SYSTEM

Traditional desktop virtual assistants and standard web-based voice interfaces present several critical functional shortcomings:

- **High Speech Processing Latency:** Conventional engines often exhibit notable delays between user utterance completion and system response generation.
- **Inflexible Speech Playback:** Existing assistants generally do not support continuous barge-in speech interruption, forcing users to wait until the assistant completes long verbal output.
- **Monolingual Accent Rigidness:** Most desktop tools struggle with dynamic code-switching between languages during a single conversational turn.
- **Static Visual Feedback:** Standard applications rely on static taskbar icons or minimized system tray indicators, depriving users of real-time audio visual feedback.

The proposed Luna system addresses all these issues by combining local low-latency Voice Activity Detection (Silero VAD) with cloud-based Large Language Models (Groq Cloud) and a hardware-accelerated floating HUD reactor overlay (`widget.py`).

---

## 3. FEASIBILITY ANALYSIS

Before undertaking system development, a feasibility study was conducted across four main domains to ensure project viability.

### 3.1 Technical Feasibility
The technical feasibility evaluates whether the required hardware and software technologies are accessible and reliable.
- **Speech Activity Detection:** Local execution of Silero VAD in Python provides efficient frame-by-frame speech segmentation without overloading CPU cycles.
- **Artificial Intelligence Processing:** Utilizing Groq Cloud API running Llama-3.3-70b ensures cloud inference speeds exceeding 200 tokens per second.
- **Graphics & Overlay Telemetry:** PyQt5 handles hardware-accelerated frameless window overlays with translucent background composition at 60 frames per second.

### 3.2 Operational Feasibility
The system is operationally viable because it simplifies user interaction. Users can control their operating system through natural voice commands, keyboard shortcuts, or interactive mouse drag-and-drop actions on the desktop widget overlay.

### 3.3 Economic Feasibility
The project relies on open-source libraries and APIs (Python, Electron, React, PyQt5, Pygame, Faster-Whisper). It requires no specialized hardware acquisition beyond standard consumer desktop audio components, making it highly cost-effective.

### 3.4 Schedule Feasibility
The development timeline was structured into distinct phases: Audio Acquisition Pipeline, Natural Language Processing Core, Inter-Process UDP Communication, and Visual HUD Telemetry Integration.

---

## 4. SYSTEM ANALYSIS (EXISTING SYSTEM VS. PROPOSED SYSTEM)

### Existing System Characteristics
- Operating systems rely on traditional menu navigation or basic voice search tools.
- Speech playback cannot be interrupted smoothly mid-sentence without canceling the entire process.
- Audio activity visualization is minimal or absent.
- Fast speech token collisions often result in misheard or ignored voice commands.

### Proposed Luna System Advantages
- **Real-Time Speech Barge-In:** A dedicated background thread monitors microphone input during speech playback, instantly halting audio output when words like "stop" or "ruko" are detected.
- **Dynamic Visual Reactor Overlay:** A floating 60 FPS cyberpunk reactor orb provides live audio level waveforms and clear state indication (Idle, Listening, Speaking, Thinking).
- **Phonetic Token Sanitization:** Automated regex sanitization resolves fast-speech word collisions (converting phrases like "lunaset" to "luna set").
- **Dynamic Bilingual Output:** Powered by Edge-TTS, the system automatically detects script types to switch between English and Hindi neural voices naturally.

---

## 5. SOFTWARE REQUIREMENT SPECIFICATIONS (SRS)

### 5.1 Functional Requirements
- **Wake-Word Gating:** Incoming speech audio is evaluated to verify the presence of "Luna" or its phonetic equivalents before executing systemic actions.
- **Audio Output Interruption:** The assistant must immediately stop audio playback upon receiving a cancellation command.
- **Interactive Drag-and-Drop Positioning:** Users can reposition the floating orb anywhere on screen using mouse drag operations, with coordinates saved automatically.

### 5.2 Non-Functional Requirements
- **Performance:** End-to-end processing pipeline latency from speech completion to initial audio response must stay within 800 milliseconds.
- **Framerate Stability:** The PyQt5 rendering loop must operate smoothly at 60 FPS without UI stuttering.
- **Visual Integrity:** Translucent window backgrounds must remain clean and free from opaque black background borders on Windows systems.

### 5.3 System Hardware Requirements
- Processor: Quad-core 64-bit CPU (Intel Core i5 or AMD Ryzen 5 equivalent).
- RAM: 8 GB minimum (16 GB recommended).
- Audio Input/Output: Standard microphone and speaker configuration.

### 5.4 System Software Requirements
- Operating System: Windows 10 or Windows 11 (64-bit).
- Core Runtime Environment: Python 3.10+, Node.js 18+.
- Core Libraries: PyQt5, Silero VAD, Pygame, Faster-Whisper, Groq Client, Electron, React.

---

## 6. MODULE DESCRIPTION AND ARCHITECTURE

The Luna Voice Assistant consists of four core interconnected modules:

### Module 1: Audio Input & Voice Activity Detection (VAD)
Captures live audio streams from the default system microphone using Sounddevice. Silero VAD filters out ambient background noise and extracts precise speech boundaries.

### Module 2: Natural Language Understanding & Generative Core
Transcribes validated audio blocks into clean text using Google Cloud STT with Faster-Whisper local fallback. Sanitized queries are transmitted to Groq Cloud LLM for rapid context-aware reasoning.

### Module 3: Speech Synthesis & Interruption Engine
Synthesizes LLM response text into natural neural speech via Edge-TTS. While audio plays via Pygame Mixer, an asynchronous barge-in listener runs in parallel to allow speech interruption.

### Module 4: Hardware-Accelerated HUD Reactor Overlay
A standalone PyQt5 application (`widget.py`) receiving microsecond UDP telemetry state packets on port 5555. Displays rotating arcs, particle trails, color state shifts, and real-time audio volume reactive scaling.

---

## 7. SYSTEM VERIFICATION AND CONCLUSION

System verification confirms that all components operate reliably in synchronization. Real-time UDP socket communication ensures zero lag between backend speech recognition and frontend HUD visual transitions.

In conclusion, the system study proves that Luna fulfills the requirements of a modern, responsive, and visually appealing voice AI assistant, successfully bridging the gap between desktop automation and natural human-computer interaction.
