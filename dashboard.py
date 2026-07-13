import queue
import threading
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

from memory_manager import load_chat_history, load_facts

app = Flask(__name__)
CORS(app)

# Track if the AI voice assistant loop is active or stopped
AI_ACTIVE = False

# Global queue for text commands from the web UI to Luna's brain
TEXT_COMMAND_QUEUE = queue.Queue()

# Global variable for routing follow-up responses during active commands (e.g. yes/no prompts)
PENDING_RESPONSE_QUEUE = None

# Global list of queues for SSE clients (GUI)
CLIENT_QUEUES = []

def broadcast_event(event_type: str, data: dict):
    """Broadcast an event to all connected SSE clients."""
    import json
    msg = f"event: {event_type}\ndata: {json.dumps(data)}\n\n"
    for q in CLIENT_QUEUES:
        q.put(msg)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"})


@app.route("/api/data", methods=["GET"])
def get_data():
    """Returns real-time data for the dashboard."""
    return jsonify({
        "chat_history": load_chat_history(),
        "facts": load_facts(),
        "ai_active": AI_ACTIVE
    })

@app.route("/api/chat", methods=["POST"])
def send_chat():
    """Receives a text message from the web UI and sends it to Luna."""
    global PENDING_RESPONSE_QUEUE
    data = request.json
    text = data.get("text", "").strip()
    if text:
        if PENDING_RESPONSE_QUEUE is not None:
            PENDING_RESPONSE_QUEUE.put(text)
            return jsonify({"status": "success"})
        TEXT_COMMAND_QUEUE.put(text)
        return jsonify({"status": "success"})
    return jsonify({"status": "error", "message": "Empty text"}), 400

@app.route("/api/stream", methods=["GET"])
def stream():
    """SSE endpoint for streaming events to the GUI."""
    def event_stream():
        q = queue.Queue()
        CLIENT_QUEUES.append(q)
        try:
            # Send initial comment to flush headers immediately
            yield ": connected\n\n"
            while True:
                try:
                    msg = q.get(timeout=15)
                    yield msg
                except queue.Empty:
                    # Send heartbeat comment to keep connection alive
                    yield ": heartbeat\n\n"
        finally:
            CLIENT_QUEUES.remove(q)
            
    from flask import Response
    return Response(
        event_stream(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "Pragma": "no-cache",
            "Expires": "0",
        }
    )

@app.route("/api/clear_chat", methods=["POST"])
def clear_chat():
    TEXT_COMMAND_QUEUE.put("__CLEAR_CHAT__")
    return jsonify({"status": "success"})

@app.route("/api/clear_facts", methods=["POST"])
def clear_facts():
    TEXT_COMMAND_QUEUE.put("__CLEAR_FACTS__")
    return jsonify({"status": "success"})

# ── Unified Chat Session Endpoints (Electron IPC Support) ──────────────────────
SESSIONS = {}

@app.route("/sessions", methods=["GET"])
def list_sessions():
    """List all session IDs with message counts."""
    # Incorporate the local memory manager chat history as the default session
    default_history = load_chat_history()
    result = [{"id": "default", "count": len(default_history)}]
    for sid, msgs in SESSIONS.items():
        if sid != "default":
            result.append({"id": sid, "count": len(msgs)})
    return jsonify(result)

@app.route("/history/<session_id>", methods=["GET"])
def get_history(session_id):
    """Return conversation history for a session."""
    if session_id == "default":
        return jsonify(load_chat_history())
    return jsonify(SESSIONS.get(session_id, []))

@app.route("/sessions/<session_id>", methods=["DELETE"])
def delete_session(session_id):
    """Delete a chat session."""
    if session_id == "default":
        TEXT_COMMAND_QUEUE.put("__CLEAR_CHAT__")
    else:
        SESSIONS.pop(session_id, None)
    return jsonify({"success": True})

@app.route("/api/start_ai", methods=["POST"])
def start_ai():
    global AI_ACTIVE
    AI_ACTIVE = True
    TEXT_COMMAND_QUEUE.put("__START_AI__")
    return jsonify({"status": "success"})

@app.route("/api/stop_ai", methods=["POST"])
def stop_ai():
    global AI_ACTIVE
    AI_ACTIVE = False
    TEXT_COMMAND_QUEUE.put("__STOP_AI__")
    return jsonify({"status": "success"})

@app.route("/api/voice", methods=["POST"])
def set_voice():
    """Sets the TTS voice in main.py"""
    data = request.json
    voice = data.get("voice", "").strip()
    if voice:
        TEXT_COMMAND_QUEUE.put(f"__SET_VOICE__:{voice}")
        return jsonify({"status": "success"})
    return jsonify({"status": "error"}), 400

@app.route("/api/widget", methods=["POST"])
def set_widget():
    """Toggles the python widget"""
    data = request.json
    show = data.get("show")
    if show is not None:
        cmd = "__SHOW_WIDGET__" if show else "__HIDE_WIDGET__"
        TEXT_COMMAND_QUEUE.put(cmd)
        return jsonify({"status": "success"})
    return jsonify({"status": "error"}), 400

@app.route("/api/voice_feedback", methods=["POST"])
def set_voice_feedback():
    """Toggles voice feedback"""
    data = request.json
    enabled = data.get("enabled")
    if enabled is not None:
        cmd = f"__SET_VOICE_FEEDBACK__:{enabled}"
        TEXT_COMMAND_QUEUE.put(cmd)
        return jsonify({"status": "success"})
    return jsonify({"status": "error"}), 400

@app.route("/api/stt_engine", methods=["POST"])
def set_stt_engine():
    """Sets the active Speech-to-Text engine"""
    data = request.json
    engine = data.get("engine", "").strip()
    if engine:
        TEXT_COMMAND_QUEUE.put(f"__SET_STT_ENGINE__:{engine}")
        return jsonify({"status": "success"})
    return jsonify({"status": "error"}), 400

def start_dashboard():
    """Starts the Flask server in a background thread."""
    def run():
        # suppress flask output
        import logging
        log = logging.getLogger('werkzeug')
        log.setLevel(logging.ERROR)
        app.run(host="0.0.0.0", port=5000, use_reloader=False, debug=False, threaded=True)
        
    t = threading.Thread(target=run, daemon=True)
    t.start()
    print("[Dashboard] Running on http://localhost:5000")
