# 🌙 LUNA AI — Intelligent Desktop Voice Assistant

> **"Your PC, Supercharged with AI."**
>
> A fully offline-capable, bilingual (English + Hindi), voice-controlled AI assistant for Windows — with a premium Electron desktop app, smart home integration, and a gamified productivity system.

---

## 📌 Table of Contents

1. [What is Luna AI?](#what-is-luna-ai)
2. [Problem Statement](#problem-statement)
3. [How Luna AI Works — Architecture](#how-luna-ai-works--architecture)
4. [Core Features (25+ Modules)](#core-features-25-modules)
5. [Technology Stack](#technology-stack)
6. [User Benefits](#user-benefits)
7. [How to Earn Through Luna AI](#how-to-earn-through-luna-ai)
8. [Competitive Analysis](#competitive-analysis)
9. [Use Cases — Who Benefits?](#use-cases--who-benefits)
10. [System Requirements](#system-requirements)
11. [Future Roadmap](#future-roadmap)
12. [Team & Credits](#team--credits)

---

## What is Luna AI?

Luna AI is a **next-generation desktop AI voice assistant** built in Python, designed to transform how users interact with their Windows PC. Unlike cloud-only assistants (Siri, Alexa, Google Assistant), Luna operates with a **hybrid offline + online architecture** — wake-word detection works entirely offline, while AI conversations are powered by state-of-the-art LLMs.

### Key Highlights

| Feature | Description |
|---|---|
| **Platform** | Windows Desktop (Electron + Python) |
| **Voice Engine** | Offline wake-word (Vosk) + Cloud STT (Groq Whisper) |
| **AI Brain** | Llama 3.3 70B via Groq (streaming responses) |
| **Vision** | Llama 4 Scout 17B — can see and analyze your screen |
| **TTS** | Microsoft Edge Neural TTS (20+ natural voices) |
| **Languages** | English + Hindi (Devanagari) — fully bilingual |
| **GUI** | Premium Electron desktop app (React + TypeScript) |
| **Widget** | Cyberpunk floating voice reactor overlay (PyQt5) |

---

## Problem Statement

Modern PC users face several pain points:

1. **Repetitive Tasks** — Opening apps, searching the web, adjusting settings — all require multiple clicks and keyboard inputs.
2. **No Voice Control on Desktop** — While phones have Siri/Google, desktops lack a comparable voice assistant.
3. **Language Barrier** — Most AI assistants only support English. Indian users who speak Hindi/Hinglish are underserved.
4. **Privacy Concerns** — Cloud-only assistants (Alexa, Cortana) listen 24/7 and send audio to remote servers.
5. **Productivity Gaps** — No assistant helps you stay focused, track habits, or gamify your workflow.

### Luna's Solution

Luna AI addresses all of these by providing a **locally-activated, bilingual, multi-modal AI assistant** that works right on your desktop — with offline wake-word detection ensuring your privacy, and powerful cloud AI for intelligent responses.

---

## How Luna AI Works — Architecture

### High-Level Architecture Diagram

```
┌──────────────────────────────────────────────────────────────┐
│                      USER INTERACTION                         │
│   🎤 Voice (Microphone)     ⌨️ Text (Chat UI)     📷 Screen  │
└──────────┬──────────────────────┬──────────────────┬─────────┘
           │                      │                  │
           ▼                      ▼                  ▼
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│  WAKE-WORD       │  │  WEB DASHBOARD   │  │  VISION ENGINE   │
│  DETECTION       │  │  (Flask + SSE)   │  │  (Llama 4 Scout) │
│  Vosk (OFFLINE)  │  │  Port 5000       │  │  Screen Capture  │
└────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘
         │                     │                      │
         ▼                     ▼                      ▼
┌──────────────────────────────────────────────────────────────┐
│                    SPEECH-TO-TEXT (STT)                       │
│            Groq Whisper Large V3 Turbo (Cloud)               │
│        Ring Buffer System — captures full sentences           │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                   LLM INTENT DETECTION                       │
│         Llama 3.3 70B (Groq) — JSON intent classifier        │
│   Understands 30+ intents: open_app, weather, reminder,      │
│   play_music, volume, brightness, vision, automate, etc.     │
└──────────────────────────┬───────────────────────────────────┘
                           │
              ┌────────────┼────────────────┐
              ▼            ▼                ▼
┌───────────────┐ ┌──────────────┐ ┌──────────────────┐
│  LOCAL CMDS   │ │  AI RESPONSE │ │   WEB SEARCH     │
│  App Launch   │ │  Groq Stream │ │   DuckDuckGo     │
│  System Ctrl  │ │  (Llama 3.3) │ │   + Page Scrape  │
│  Volume/Bright│ │  + Memory    │ │   Real-time data │
│  Smart Home   │ │              │ │                   │
└───────┬───────┘ └──────┬───────┘ └──────┬────────────┘
        │                │                │
        ▼                ▼                ▼
┌──────────────────────────────────────────────────────────────┐
│                   TEXT-TO-SPEECH (TTS)                        │
│        Microsoft Edge Neural TTS (Streaming)                 │
│    Auto-switches Hindi/English voice dynamically             │
│    Sentence-by-sentence pipeline (speak-as-it-generates)     │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                      USER OUTPUT                              │
│   🔊 Speaker    📱 Chat UI (SSE streaming)   🟢 Widget Orb   │
└──────────────────────────────────────────────────────────────┘
```

### Step-by-Step Workflow

1. **Wake-Word Detection (Offline)** — Vosk runs locally on the CPU. When you say "Luna", it activates instantly — no internet required.
2. **Ring Buffer Capture** — A 30-second rolling audio buffer captures your full sentence in one breath (e.g., "Luna, play Shape of You on YouTube").
3. **Speech-to-Text** — The captured audio is transcribed using Groq's Whisper Large V3 Turbo — one of the fastest and most accurate STT models.
4. **Intent Detection** — The transcribed text is classified by Llama 3.3 70B into one of 30+ structured intents (e.g., `open_app`, `weather`, `play_music`).
5. **Command Execution** — Based on the detected intent, Luna executes the appropriate action: opening an app, adjusting volume, fetching weather, etc.
6. **AI Conversation** — If no specific intent is matched, Luna streams a conversational response from Llama 3.3 70B with full conversation memory.
7. **Text-to-Speech** — The response is spoken aloud using Edge Neural TTS with dynamic voice switching (English ↔ Hindi) and streaming playback.

---

## Core Features (25+ Modules)

### 🎤 1. Voice Interaction System

| Component | Technology | Detail |
|---|---|---|
| Wake Word | Vosk (Offline) | Supports "Luna", "Hey Luna", "OK Luna", "Hello Luna" (Regex word-boundary matching) |
| STT | Groq Whisper V3 Turbo | Bilingual (English + Hindi/Hinglish) with context-specific prompts |
| TTS | Microsoft Edge Neural TTS | 20+ natural voices, dynamic Hindi↔English switching |
| Barge-In | Real-Time Interrupt | Say "Stop", "Chup", "Bas" to instantly stop speech mid-sentence |
| Stream Engine | Persistent Stream | A single global `sd.RawInputStream` alive for the system's lifecycle |
| Barge-In STT | Vosk `PartialResult` | Processes voice hypothesis 4x per second (<250ms interruption response) |
| Mic Interlock | Stream Suspension | Suspends background wake stream during active Google STT dictation to prevent WASAPI conflicts |

**How it works:**
- **Persistent Stream & Shared Queue:** A single thread-safe `RawInputStream` continuously puts 16kHz audio data into a shared queue.
- **Vosk Restricted Vocabulary:** The local Vosk recognizer runs on a small vocabulary of ~40 words (common prefixes, wake words, quick actions), ensuring near-instant CPU processing without background hum hangs.
- **Sentence Capture:** The assistant dynamically captures the user's complete sentence by monitoring silence levels relative to background noise floor.
- **Interruption Queue Isolation:** While speaking, the main thread sleeps and yields the queue entirely to the background barge-in thread to avoid frame splitting. When speech finishes, the barge-in thread shuts down cleanly to prevent zombie queue-polling conflicts.

---

### 🧠 2. AI Brain — Conversational Intelligence

- **Model:** Llama 3.3 70B Versatile (via Groq API)
- **Personality:** "Warm and witty AI assistant — Siri meets a best friend"
- **Streaming:** Responses are streamed token-by-token; TTS speaks sentence-by-sentence as they generate
- **Conversation Memory:** Last 10 messages are retained for contextual continuity
- **Bilingual:** Automatically responds in Hindi (Devanagari script) when addressed in Hindi

**System Prompt Highlights:**
> "You are Luna, a warm and witty AI assistant. Sound human. Use contractions. Show personality. Be warm, occasionally funny, never robotic. If the user speaks Hindi, reply in Devanagari script."

---

### 👁️ 3. Computer Vision — "Luna, Look at My Screen"

- **Model:** Llama 4 Scout 17B (via Groq Vision API)
- **Capabilities:**
  - Captures a screenshot of the user's entire screen
  - Analyzes and describes what's visible
  - Can answer questions about on-screen content
  - **Vision + Typing:** Can look at a form on screen and auto-fill answers by simulating keyboard input

**Example Commands:**
- "Luna, what's on my screen?"
- "Luna, look at this code and write a review"
- "Luna, look at the form and fill it in"

---

### 🌐 4. Real-Time Web Search (Deep Search)

- **Engine:** DuckDuckGo (no API key required — free & private)
- **Deep Search Mode:** Doesn't just return titles/snippets — actually fetches and reads page content from the top results
- **Auto-Trigger:** Intelligently detects when a query needs live web data (sports scores, stock prices, current events, trending topics)

**Pattern Detection Includes:**
- Sports: IPL scores, World Cup results, team names (RCB, CSK, MI, etc.)
- Finance: Stock prices, Bitcoin, Sensex, Nifty
- Current events: Elections, breaking news, trending topics
- Explicit: "Search for...", "Look up...", "Find out..."

---

### 📱 5. App Launcher & Manager

- **146+ known applications** mapped with direct commands
- **Categories:** Windows built-ins, UWP/Store apps, Microsoft Office, Dev tools, Adobe Suite, Gaming, Browsers
- **Fuzzy Matching:** "photo shop" → Photoshop, "vs code" → Visual Studio Code
- **Auto-Discovery:** Scans Start Menu shortcuts as a fallback for any installed app
- **Close Apps:** "Luna, close Chrome" → kills the process via `taskkill`

**Supported Apps Include:**
- Windows: Notepad, Calculator, Paint, File Explorer, Task Manager, PowerShell, Terminal
- Office: Word, Excel, PowerPoint, Outlook, OneNote, Teams
- Creative: Photoshop, Illustrator, Premiere Pro, After Effects, Figma
- Dev: VS Code, Android Studio, PyCharm, IntelliJ, Sublime Text, Docker, Postman
- Entertainment: Spotify, Discord, Steam, VLC, OBS Studio

---

### 🌤️ 6. Weather & News

**Weather:**
- Powered by OpenWeatherMap API
- Provides: temperature, feels-like, humidity, wind speed, description
- Flexible city extraction: "weather in Mumbai", "Mumbai ka weather", "what's the weather like in Delhi"

**News:**
- Powered by NewsAPI
- Top headlines (India) or topic-specific search
- Reads top 3 headlines with descriptions
- Supports: "news about technology", "latest sports news", "MP headlines"

---

### 🎵 7. Music Player

- **Backend:** yt-dlp (YouTube) + pygame mixer
- **Features:**
  - Search & play any song by name from YouTube
  - Pause / Resume / Stop / Next Track
  - Volume control (independent of system volume)
  - **TTS Ducking:** Auto-pauses music while Luna speaks, resumes after
  - **Focus Soundscapes:** Binaural beats, rain sounds, lo-fi study beats for deep work

---

### 🏠 8. Smart Home Control (IoT)

- **Platform:** Tuya / Smart Life (via TinyTuya)
- **Devices:** Lights, fans, plugs — any Tuya-compatible device
- **Commands:** "Turn on bedroom light", "Switch off the fan", "Power off plug"
- **Local Control:** Communicates directly with devices on the local network (no cloud delay)

---

### ⚙️ 9. System Control

A comprehensive system control module covering:

| Category | Commands |
|---|---|
| **Volume** | Set to %, increase/decrease, max/min, mute/unmute |
| **Brightness** | Set to %, increase/decrease, max/min |
| **Media Keys** | Play/Pause, Next Track, Previous Track |
| **Window Management** | Focus, minimize, maximize, close, minimize all (Win+D) |
| **System** | Shutdown, Restart, Lock |
| **Screenshot** | Full-screen capture saved to Pictures |

---

### 📝 10. AI Writer & Dictation

Luna can type text directly into any application window:

- **AI Mode:** "Luna, write an application for leave" → Generates formal text via LLM and types it out
- **Dictation Mode:** "Luna, write my own words" → Listens and types exactly what you dictate
- **Vision + Write Mode:** "Luna, look at my screen and answer the question" → Reads the screen and types the answer

---

### 🤖 11. Desktop Automation Agent

- **How it works:** User describes a task in natural language → Luna generates a Python script using Llama 3.3 → Asks for confirmation → Executes the script
- **Safety:** 15-second timeout, can be cancelled mid-execution with "Stop"
- **Examples:**
  - "Organize my downloads folder by file type"
  - "Rename all images on my desktop with sequential numbers"
  - "Create a folder structure for a new project"

---

### 🧠 12. Long-Term Memory System

Luna remembers facts about you across sessions:

- **Automatic Extraction:** Detects statements like "My name is Abhishek", "I live in Umaria", "My favorite color is blue" — saves them automatically
- **Persistent Storage:** Facts are saved to `~/Luna_Memory/user_facts.json`
- **Context-Aware:** Facts are injected into the system prompt so Luna can reference them naturally in conversation
- **Manual Trigger:** "Luna, remember that my project is Luna AI"

---

### ⏰ 13. Reminder Engine

- **Set Reminders:** "Remind me to sleep in 5 minutes", "2 minutes ka timer lagao"
- **Flexible Units:** Seconds, minutes, hours
- **Background Daemon:** Checks every second for due reminders
- **Actions:** Add, list, cancel reminders
- **Spoken Alerts:** "Reminder: It is time to sleep."

---

### 🎮 14. Gamified Productivity System

Luna makes productivity addictive with XP, levels, and streaks:

| Mechanic | Detail |
|---|---|
| **XP System** | Earn XP for actions: morning briefing (100), focus session (200-500), automation (150), reminders (100) |
| **Leveling** | Level 1→2 needs 1000 XP, Level 2→3 needs 2000 XP (progressive scaling) |
| **Streaks** | Active within 24 hours increases streak multiplier (up to 10x = +100% bonus XP) |
| **Morning Briefing** | Daily weather + stats + reminders + system health check |
| **Focus Soundscapes** | Binaural beats / rain / lo-fi — earns double XP during focus sessions |

---

### 🖥️ 15. Premium Desktop GUI (Electron)

- **Framework:** Electron + React + TypeScript + Vite + TailwindCSS
- **Features:**
  - Real-time streaming chat interface (SSE)
  - Voice control toggle (Start/Stop AI)
  - Voice selection (20+ neural voices)
  - Chat history with session management
  - Widget toggle
  - Workspace launcher
- **Design:** Framer Motion animations, Lucide React icons, Zustand state management, React Markdown rendering

---

### 🟢 16. Cyberpunk Floating Widget

A futuristic floating voice reactor overlay built with PyQt5:

- **Triple-ring rotating reactor** with segmented arcs
- **Pulsing energy waves** radiating outward during speech
- **Particle trails** with velocity-based stretching
- **State-based color shifts:**
  - 🔵 **Idle** — Cyan
  - 🟢 **Listening** — Green
  - 🟣 **Speaking** — Purple
  - 🟡 **Thinking** — Amber
- **Voice-reactive:** Pulses and particles respond to microphone RMS levels
- **Always-on-top:** Floats on screen edge, communicates with Luna via UDP

---

### 🔍 17. LLM Intent Detection Engine

The brain of Luna's command router — a 30+ intent classification system powered by Llama 3.3:

**All Supported Intents:**

| Intent | Description | Example |
|---|---|---|
| `open_website` | Open a website | "Open YouTube" |
| `open_app` | Launch an application | "Open Photoshop" |
| `open_workspace` | Deploy a workspace | "Launch coding workspace" |
| `play_music` | Play a song | "Play Shape of You" |
| `youtube_channel` | Open a YT channel | "Open MrBeast channel" |
| `search` | Google search | "Search best laptops 2025" |
| `search_site` | Site-specific search | "Search on Amazon for shoes" |
| `weather` | Get weather | "Mumbai ka weather" |
| `news` | Get news | "Latest tech news" |
| `time` / `date` | Tell time/date | "What time is it?" |
| `close_app` | Close an app | "Close Chrome" |
| `compose_email` | Open Gmail compose | "Compose email" |
| `email` | Send/read emails | "Send email to john@..." |
| `send_whatsapp` | Open WhatsApp | "Send WhatsApp message" |
| `advanced_whatsapp` | WhatsApp to contact | "Message Rahul on WhatsApp" |
| `screenshot` | Capture screen | "Take a screenshot" |
| `pc_stats` | System health | "How much RAM am I using?" |
| `clipboard` | Clipboard manager | "Copy this text" |
| `file_manager` | Create/delete files | "Create folder on desktop" |
| `reminder` | Set reminders | "Remind me in 5 minutes" |
| `write_text` | AI writing/dictation | "Write an application" |
| `vision` | Analyze screen | "What's on my screen?" |
| `vision_type` | Screen → typing | "Read screen and type answer" |
| `automate` | Desktop automation | "Organize my desktop" |
| `remember` | Save memory | "Remember my name is Alex" |
| `volume` | Volume control | "Volume 50 percent" |
| `brightness` | Brightness control | "Increase brightness" |
| `media` | Media keys | "Next song" |
| `window` | Window management | "Minimize all windows" |
| `system` | Shutdown/restart | "Lock the PC" |
| `greeting` | Hello | "Hey Luna" |
| `farewell` | Goodbye | "Bye Luna" |
| `conversation` | General chat | "Who invented the internet?" |

---

### 🌐 18. Fast Website Opener

- **Quick Sites Database:** 20+ popular sites mapped (YouTube, Gmail, WhatsApp, Instagram, GitHub, Netflix, Amazon, etc.)
- **TLD Probing:** If a site isn't known, Luna tries `.com`, `.in`, `.co.in`, `.org`, `.io`, `.app`, `.net` in parallel
- **Search Fallback:** If no TLD works, searches DuckDuckGo for the official website and opens the top result
- **Response Time:** Uses parallel `HEAD` requests with a 1.2s timeout for near-instant resolution

---

### 📊 19. PC Health Monitor

Real-time system statistics:
- CPU usage percentage
- RAM usage (used/total GB)
- Battery level and charging status
- Disk space (% full + free GB)
- Running process count
- Comprehensive health report with warnings

---

### 📋 20. Clipboard Manager

- Read clipboard contents aloud
- Write text to clipboard
- Clear clipboard

---

### 📁 21. File Manager

- Create files and folders on Desktop, Documents, Downloads
- Delete files and folders
- List directory contents

---

### 🌅 22. Morning Briefing

A personalized daily briefing that includes:
1. Time-aware greeting ("Good morning!", "Good afternoon!")
2. Weather report for your city
3. Gamified productivity stats (level, XP, streak)
4. Pending reminders
5. System health report (CPU, RAM)
6. Call-to-action: "Say 'Focus Mode' to start and earn double XP!"

---

### 🔊 23. Pre-Cached Audio

Common phrases are pre-generated at startup for **zero-latency playback**:
- "Yes?", "Good morning!", "Done!", "Got it!", "Luna online.", "Let me check that."
- Cached to disk — only generated once, reused across sessions

---

### 🗣️ 24. Bilingual Intelligence

Luna is **truly bilingual** — not just translation:
- If user speaks Hindi/Hinglish, Luna responds in **fluent Devanagari Hindi**
- TTS automatically switches to Hindi neural voice (`hi-IN-SwaraNeural` or `hi-IN-MadhurNeural`)
- Whisper STT is prompted with bilingual vocabulary for accurate transcription
- Phonetic corrections handle Indian accent STT anomalies (UIDAI, IGNTU, MPONLINE, etc.)

---

### 🏗️ 25. Workspace Launcher

Pre-configured workspace profiles that open multiple apps at once:
- **Coding Workspace** — VS Code, Terminal, Chrome, etc.
- **Gaming Workspace** — Steam, Discord, etc.
- **Study Workspace** — Browser, Notes, Music
- **Office Workspace** — Word, Excel, Outlook
- **Video Editing Workspace** — Premiere Pro, After Effects, etc.

---

## Technology Stack

### Backend (Python)

| Technology | Purpose |
|---|---|
| **Python 3.11+** | Core application runtime |
| **Groq SDK** | LLM API (Llama 3.3 70B, Whisper, Llama 4 Scout Vision) |
| **Vosk** | Offline wake-word detection |
| **Edge-TTS** | Neural text-to-speech (Microsoft voices) |
| **Pygame** | Audio playback engine |
| **SpeechRecognition** | Microphone input handling |
| **SoundDevice + NumPy** | Raw audio stream processing |
| **Flask + Flask-CORS** | Web dashboard API server |
| **PyQt5** | Floating cyberpunk widget overlay |
| **TinyTuya** | Smart home device control |
| **Pycaw** | Windows volume control |
| **screen_brightness_control** | Brightness control |
| **psutil** | System health monitoring |
| **pyautogui** | Keyboard simulation (AI writing) |
| **pygetwindow** | Window management |
| **yt-dlp** | YouTube audio download (music player) |
| **DuckDuckGo Search** | Web search engine |
| **python-dotenv** | Environment variable management |

### Frontend (Electron Desktop App)

| Technology | Purpose |
|---|---|
| **Electron 35** | Desktop application shell |
| **React 18** | UI framework |
| **TypeScript** | Type-safe development |
| **Vite 6** | Build tool & dev server |
| **TailwindCSS 3** | Utility-first styling |
| **Framer Motion** | Smooth animations |
| **Zustand** | State management |
| **Lucide React** | Icon library |
| **React Markdown** | Chat message rendering |
| **React Router** | Page navigation |

---

## User Benefits

### 🎯 For Students

- **Hands-free research:** "Luna, search for machine learning algorithms on Wikipedia"
- **Focus Mode:** Binaural beats and lo-fi study music with distraction blocking
- **AI Writing:** Generate applications, essays, poems, and more
- **Reminders:** "Remind me to submit assignment in 2 hours"
- **Morning Briefing:** Start your day organized

### 💼 For Professionals

- **Productivity Boost:** Open workspaces with a single voice command
- **Email & Communication:** Compose emails, send WhatsApp messages
- **System Monitoring:** Real-time CPU, RAM, battery status
- **Desktop Automation:** Automate repetitive file organization tasks
- **Multi-tasking:** Control volume, brightness, media while working

### 🏠 For Home Users

- **Smart Home Control:** Voice-control lights, fans, and plugs
- **Entertainment:** Play music, open Netflix, YouTube — all by voice
- **Convenience:** "Luna, what's the weather today?", "Luna, latest news"
- **Accessibility:** Hands-free PC control for users with mobility challenges

### 🔒 Privacy & Security

- **Offline Wake Word:** No audio is sent to the cloud until you say "Luna"
- **Local Processing:** Wake-word detection runs entirely on your CPU
- **No Always-On Mic:** The cloud STT only activates after explicit wake-word confirmation
- **Open Source:** Full transparency — inspect every line of code

---

## How to Earn Through Luna AI

### 💰 1. SaaS (Software as a Service)

| Tier | Price | Features |
|---|---|---|
| **Free** | $0/month | Basic voice commands, 50 AI queries/day |
| **Pro** | $9.99/month | Unlimited AI queries, vision, automation, smart home |
| **Enterprise** | $29.99/month | Custom deployment, API access, priority support |

### 💰 2. Desktop Application Sales

- Package Luna as a **standalone Windows installer** (already configured with Electron Builder + NSIS)
- Sell on platforms: **Gumroad, Itch.io, Microsoft Store**
- One-time purchase: **$19.99 – $49.99**

### 💰 3. Smart Home Integration Partnerships

- Partner with **Tuya, Smart Life, Google Home, Alexa** ecosystem
- Offer Luna as a **premium control interface** for IoT devices
- Revenue: **Affiliate commissions + integration fees**

### 💰 4. API & Developer Ecosystem

- Open Luna's intent detection and automation engine as an **API**
- Allow third-party developers to build plugins and integrations
- Revenue model: **API usage fees + marketplace commission**

### 💰 5. Custom Enterprise Deployments

- Deploy Luna for **offices, call centers, hospitals**
- Custom voice profiles, domain-specific knowledge bases
- Revenue: **$500 – $5000 per deployment + monthly maintenance**

### 💰 6. Freelancing & Services

- Offer **custom voice assistant development** services on Fiverr, Upwork
- Build specialized assistants for clients using Luna's architecture
- Revenue: **$200 – $2000 per project**

### 💰 7. Educational Content & Courses

- Create tutorials: "Build Your Own AI Voice Assistant with Python"
- Platforms: **Udemy, YouTube, Skillshare**
- Revenue: **Ad revenue + course sales + sponsorships**

### 💰 8. Open Source Sponsorship

- Host on GitHub with a sponsor button
- Platforms: **GitHub Sponsors, Patreon, Buy Me a Coffee**
- Revenue: **Recurring donations from community**

---

## Competitive Analysis

| Feature | Luna AI | Siri | Alexa | Google Asst. | Cortana |
|---|---|---|---|---|---|
| Desktop Voice Control | ✅ | ❌ | ❌ | ❌ | ⚠️ Discontinued |
| Offline Wake Word | ✅ | ✅ | ✅ | ✅ | ✅ |
| Hindi/Bilingual | ✅ | ⚠️ Limited | ⚠️ | ✅ | ❌ |
| Computer Vision | ✅ | ❌ | ❌ | ❌ | ❌ |
| Desktop Automation | ✅ | ❌ | ❌ | ❌ | ❌ |
| App Launcher (146+) | ✅ | ❌ | ❌ | ❌ | ⚠️ |
| Smart Home | ✅ | ✅ | ✅ | ✅ | ❌ |
| AI Writing | ✅ | ❌ | ❌ | ⚠️ | ❌ |
| Gamification/XP | ✅ | ❌ | ❌ | ❌ | ❌ |
| Open Source | ✅ | ❌ | ❌ | ❌ | ❌ |
| Free to Use | ✅ | ✅ | ⚠️ | ✅ | — |
| Custom Voice | ✅ 20+ | ❌ | ⚠️ | ❌ | ❌ |
| Web Search (Deep) | ✅ | ⚠️ | ⚠️ | ✅ | ❌ |
| Streaming TTS | ✅ | ✅ | ✅ | ✅ | ❌ |
| Conversation Memory | ✅ | ❌ | ❌ | ⚠️ | ❌ |
| Long-Term Memory | ✅ | ❌ | ❌ | ❌ | ❌ |

**Luna's Unique Advantages:**
1. **Only desktop assistant** with computer vision + automation
2. **Only assistant** with gamified productivity (XP, levels, streaks)
3. **Truly bilingual** with Devanagari Hindi support
4. **Open source** and fully customizable
5. **Cyberpunk floating widget** — no competitor has this

---

## Use Cases — Who Benefits?

### 🎓 Students & Researchers
- Hands-free studying with focus soundscapes
- Quick research via voice-commanded web searches
- AI-generated content (essays, applications, summaries)
- Exam preparation with reminders and timers

### 👨‍💻 Developers & Engineers
- Launch coding workspaces instantly
- Control IDE, terminal, browser by voice
- Automate file organization and project setup
- Monitor system resources during heavy builds

### 👩‍💼 Business Professionals
- Morning briefing to start the day organized
- Email composition and WhatsApp messaging
- Multi-app workspace deployment
- Real-time PC health monitoring

### 🎮 Gamers & Streamers
- Launch gaming workspaces (Steam + Discord)
- Control music and media during gameplay
- Quick web searches without Alt-Tab
- System monitoring (CPU, RAM, GPU temps)

### ♿ Accessibility Users
- Full hands-free PC control
- Voice-driven app launching and window management
- AI writing for users who cannot type
- Screen reading via computer vision

### 🏠 Home Automation Enthusiasts
- Voice-control smart home devices
- Combine PC control with IoT management
- Morning routines: weather + smart home + productivity

---

## System Requirements

| Component | Minimum | Recommended |
|---|---|---|
| **OS** | Windows 10 | Windows 11 |
| **CPU** | Intel i3 / Ryzen 3 | Intel i5 / Ryzen 5+ |
| **RAM** | 4 GB | 8 GB+ |
| **Storage** | 500 MB (app) + 50 MB (Vosk model) | 1 GB+ |
| **Microphone** | Any USB/built-in mic | Noise-cancelling mic |
| **Internet** | Required for AI queries | Broadband for streaming TTS |
| **Python** | 3.10+ | 3.11+ |
| **Node.js** | 18+ (for Electron GUI) | 20+ |

---

## Future Roadmap

### Phase 1 — Near Term
- [ ] Cross-platform support (macOS, Linux)
- [ ] Mobile companion app (React Native)
- [ ] Plugin marketplace for community extensions
- [ ] Multi-language support (Tamil, Telugu, Bengali, etc.)

### Phase 2 — Mid Term
- [ ] On-device LLM (Llama 3.2 3B for offline AI)
- [ ] Calendar integration (Google Calendar, Outlook)
- [ ] Task management (Todoist, Notion integration)
- [ ] Email reading and summarization
- [ ] Advanced automation with screen recording & replay

### Phase 3 — Long Term
- [ ] Multi-user profiles with separate memory stores
- [ ] Enterprise admin dashboard
- [ ] Custom wake-word training
- [ ] Real-time translation mode (Hindi ↔ English live)
- [ ] AR/VR integration for spatial computing

---

## Team & Credits

| Role | Name |
|---|---|
| **Developer** | Abhishek Vishwakarma |
| **Project** | Luna AI — Major Project 1 |
| **Repository** | [GitHub](https://github.com/Abhiconic/major-project-1) |

### Open Source Libraries Used

| Library | License | Purpose |
|---|---|---|
| Vosk | Apache 2.0 | Offline speech recognition |
| Edge-TTS | MIT | Neural text-to-speech |
| Groq SDK | Apache 2.0 | LLM API client |
| Pygame | LGPL | Audio playback |
| Flask | BSD | Web server |
| PyQt5 | GPL v3 | Widget overlay |
| Electron | MIT | Desktop app shell |
| React | MIT | UI framework |
| DuckDuckGo Search | MIT | Web search |

---

## Summary

Luna AI is not just another voice assistant — it's a **complete desktop AI ecosystem** that combines:

- 🎤 **Voice Control** — Hands-free PC operation
- 🧠 **AI Intelligence** — Llama 3.3 70B for natural conversation
- 👁️ **Computer Vision** — Screen analysis and understanding
- 🤖 **Automation** — AI-generated Python scripts for desktop tasks
- 🏠 **Smart Home** — IoT device control
- 🎮 **Gamification** — XP, levels, and streaks for productivity
- 🌐 **Real-Time Search** — Live web data integration
- 💾 **Memory** — Remembers facts about you across sessions
- 🎨 **Premium UI** — Electron desktop app + cyberpunk widget

> **Luna AI transforms your Windows PC into an intelligent, voice-powered command center.**

---

*Built with ❤️ by Abhishek Vishwakarma*
