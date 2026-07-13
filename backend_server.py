"""
Luna AI — Backend Server
Flask REST API that bridges the Electron frontend to the existing Python AI system.

Run this file directly with: python backend_server.py
Or it gets spawned automatically by Electron main process.
"""

import os
import sys
import json
import time
import threading
import traceback
from pathlib import Path
from datetime import datetime

# Add project root to path so we can import Luna modules
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from flask import Flask, request, jsonify, Response, stream_with_context
from flask_cors import CORS

# ── Try to import existing Luna modules ───────────────────────────────────────
try:
    from memory_manager import MemoryManager
    memory_manager = MemoryManager()
    MEMORY_AVAILABLE = True
except Exception as e:
    print(f"[Backend] Memory manager not available: {e}")
    memory_manager = None
    MEMORY_AVAILABLE = False

# ── Try to import Groq for AI responses ───────────────────────────────────────
try:
    from groq import Groq
    from dotenv import load_dotenv
    load_dotenv()
    groq_client = Groq(api_key=os.getenv("GROQ_API_KEY", ""))
    GROQ_AVAILABLE = bool(os.getenv("GROQ_API_KEY"))
except Exception as e:
    print(f"[Backend] Groq not available: {e}")
    groq_client = None
    GROQ_AVAILABLE = False

# ── In-memory chat session store ─────────────────────────────────────────────
# In production, replace with SQLite or a proper DB
SESSIONS: dict = {}  # { session_id: [{"role": ..., "content": ...}] }

# ── Flask app setup ───────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app, origins=["http://localhost:5173", "file://"])

PORT = int(os.getenv("LUNA_BACKEND_PORT", "5001"))

SYSTEM_PROMPT = """You are Luna, an advanced AI desktop assistant for Windows.
You are intelligent, friendly, and highly capable. You help users with:
- System control (volume, brightness, screenshots, shutdown)
- File management (create, search, organize files)
- Music playback via YouTube
- App launching and window management
- Web searches and real-time information
- Email and WhatsApp messaging
- PC health monitoring (CPU, RAM, battery)
- Reminders and scheduling
- Clipboard management
- Smart home control

Keep responses concise and helpful. Format code in markdown code blocks.
When you cannot perform an action directly, explain what the user can do."""


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint — Electron polls this to verify backend is ready."""
    return jsonify({
        "status": "ok",
        "groq": GROQ_AVAILABLE,
        "memory": MEMORY_AVAILABLE,
        "timestamp": time.time()
    })


@app.route("/chat", methods=["POST"])
def chat():
    """
    Main chat endpoint. Accepts a message and streams the AI response.
    Uses Server-Sent Events (SSE) format for streaming.
    """
    data = request.get_json(force=True)
    user_message = data.get("message", "").strip()
    session_id = data.get("session_id", "default")

    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    # Initialize session history
    if session_id not in SESSIONS:
        SESSIONS[session_id] = []

    # Add user message to history
    SESSIONS[session_id].append({"role": "user", "content": user_message})

    # Keep last 20 messages for context window
    history = SESSIONS[session_id][-20:]

    def generate():
        full_response = ""
        try:
            if GROQ_AVAILABLE and groq_client:
                # Real Groq streaming
                stream = groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[{"role": "system", "content": SYSTEM_PROMPT}] + history,
                    stream=True,
                    max_tokens=1024,
                    temperature=0.7,
                )
                for chunk in stream:
                    token = chunk.choices[0].delta.content or ""
                    if token:
                        full_response += token
                        # SSE format
                        yield f"data: {json.dumps({'token': token})}\n\n"
            else:
                # Offline fallback response
                offline_msg = (
                    "⚠️ **Offline Mode** — Groq API key not configured.\n\n"
                    "To enable full AI capabilities:\n"
                    "1. Go to **Settings** → Enter your Groq API key\n"
                    "2. Get a free key at [console.groq.com](https://console.groq.com)\n\n"
                    f"You said: *{user_message}*"
                )
                # Stream word by word for effect
                for word in offline_msg.split(" "):
                    token = word + " "
                    full_response += token
                    yield f"data: {json.dumps({'token': token})}\n\n"
                    time.sleep(0.03)

            # Save assistant response to history
            SESSIONS[session_id].append({"role": "assistant", "content": full_response.strip()})

            # Save to memory if enabled
            if MEMORY_AVAILABLE and memory_manager:
                try:
                    memory_manager.save_interaction(user_message, full_response.strip())
                except Exception:
                    pass

        except Exception as e:
            error_msg = f"Error: {str(e)}"
            yield f"data: {json.dumps({'token': error_msg})}\n\n"
            traceback.print_exc()

        yield "data: [DONE]\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        }
    )


@app.route("/history/<session_id>", methods=["GET"])
def get_history(session_id):
    """Return conversation history for a session."""
    history = SESSIONS.get(session_id, [])
    return jsonify(history)


@app.route("/sessions", methods=["GET"])
def list_sessions():
    """List all session IDs with message counts."""
    return jsonify([
        {"id": sid, "count": len(msgs)}
        for sid, msgs in SESSIONS.items()
    ])


@app.route("/sessions/<session_id>", methods=["DELETE"])
def delete_session(session_id):
    """Delete a chat session."""
    SESSIONS.pop(session_id, None)
    return jsonify({"success": True})


@app.route("/memory", methods=["GET"])
def get_memory():
    """Return all stored memory items."""
    if not MEMORY_AVAILABLE or not memory_manager:
        return jsonify([])
    try:
        items = memory_manager.get_all() if hasattr(memory_manager, 'get_all') else []
        return jsonify(items)
    except Exception:
        return jsonify([])


@app.route("/memory/<memory_id>", methods=["DELETE"])
def delete_memory(memory_id):
    """Delete a specific memory item."""
    if MEMORY_AVAILABLE and memory_manager and hasattr(memory_manager, 'delete'):
        memory_manager.delete(memory_id)
    return jsonify({"success": True})


@app.route("/memory", methods=["DELETE"])
def clear_memory():
    """Clear all memories."""
    if MEMORY_AVAILABLE and memory_manager and hasattr(memory_manager, 'clear'):
        memory_manager.clear()
    return jsonify({"success": True})


if __name__ == "__main__":
    import sys
    # Force UTF-8 output on Windows to avoid encoding errors
    if sys.stdout.encoding != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    print(f"[Luna Backend] Starting on http://127.0.0.1:{PORT}")
    print(f"[Luna Backend] Groq AI: {'OK' if GROQ_AVAILABLE else 'No API key - offline mode'}")
    print(f"[Luna Backend] Memory:  {'OK' if MEMORY_AVAILABLE else 'Not available'}")
    app.run(host="127.0.0.1", port=PORT, debug=False, threaded=True)
