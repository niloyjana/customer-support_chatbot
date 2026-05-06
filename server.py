"""
server.py  —  Replica AI Customer Support
Run:  python server.py
Then open:  http://localhost:5000
"""
import os, json, uuid, datetime, time, hashlib
from flask import Flask, request, jsonify, send_from_directory
from backend.core.ai_client import AIClient
from backend.core.session_store import SessionStore
from backend.core.escalation import check_escalation

app = Flask(__name__, static_folder="frontend")
store = SessionStore("data/sessions.json")
ai = AIClient()

# ── Simple response cache (reduces duplicate API calls) ───────────────────
_cache = {}          # hash -> (reply_dict, timestamp)
_CACHE_TTL = 300     # seconds — cached answer expires after 5 min
_MIN_DELAY  = 1.5    # seconds — minimum gap between API calls
_last_call  = 0      # timestamp of last API call

def _cache_key(history):
    """Hash the last 3 messages so similar conversations hit cache."""
    recent = json.dumps(history[-3:], sort_keys=True)
    return hashlib.md5(recent.encode()).hexdigest()

def _get_cached(key):
    entry = _cache.get(key)
    if entry and (time.time() - entry[1]) < _CACHE_TTL:
        return entry[0]
    return None

def _set_cached(key, value):
    _cache[key] = (value, time.time())

def _throttle():
    global _last_call
    gap = time.time() - _last_call
    if gap < _MIN_DELAY:
        time.sleep(_MIN_DELAY - gap)
    _last_call = time.time()


# Simple per-session rate limit: max 1 AI call every 2 seconds
import time
_session_last_call = {}
RATE_LIMIT_S = 2

# ── Static frontend ────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory("frontend", "index.html")

@app.route("/css/<path:f>")
def css(f):
    return send_from_directory("frontend/css", f)

@app.route("/js/<path:f>")
def js(f):
    return send_from_directory("frontend/js", f)

# ── Sessions ───────────────────────────────────────────────────────────────
@app.route("/api/sessions", methods=["GET"])
def get_sessions():
    return jsonify(store.all_sessions())

@app.route("/api/sessions", methods=["POST"])
def create_session():
    s = store.new_session()
    return jsonify(s), 201

@app.route("/api/sessions/<sid>", methods=["GET"])
def get_session(sid):
    s = store.get_session(sid)
    if not s: return jsonify({"error": "Not found"}), 404
    return jsonify(s)

@app.route("/api/sessions/<sid>", methods=["DELETE"])
def delete_session(sid):
    store.delete_session(sid)
    return jsonify({"ok": True})


# ── Chat ───────────────────────────────────────────────────────────────────
@app.route("/api/chat/<sid>", methods=["POST"])
def chat(sid):
    body = request.get_json(force=True)
    message = (body.get("message") or "").strip()
    if not message:
        return jsonify({"error": "Empty message"}), 400

    session = store.get_session(sid)
    if not session:
        return jsonify({"error": "Session not found"}), 404

    store.add_message(sid, "user", message)

    # Rate limit check
    now = time.time()
    if now - _session_last_call.get(sid, 0) < RATE_LIMIT_S:
        wait = round(RATE_LIMIT_S - (now - _session_last_call.get(sid, 0)), 1)
        return jsonify({"error": f"Please wait {wait}s before sending another message."}), 429
    _session_last_call[sid] = now

    force_esc, esc_reason = check_escalation(message, session.get("negativeStreak", 0))

    try:
        history = store.api_history(sid)
        ckey = _cache_key(history)
        result = _get_cached(ckey)
        if result is None:
            _throttle()
            result = ai.send(history)
            _set_cached(ckey, result)
    except Exception as e:
        result = {
            "reply": f"Sorry, I couldn't connect to the AI service. ({e})",
            "category": "GENERAL", "sentiment": "NEUTRAL",
            "shouldEscalate": False, "escalationReason": None,
            "suggestedActions": [], "quickReplies": [], "confidence": 0
        }

    sentiment = result.get("sentiment", "NEUTRAL")
    streak = session.get("negativeStreak", 0)
    streak = streak + 1 if sentiment in ("NEGATIVE", "FRUSTRATED") else 0

    final_esc = force_esc or result.get("shouldEscalate", False) or streak >= 2
    final_reason = esc_reason or result.get("escalationReason") or (
        "Sustained frustration detected." if streak >= 2 else None)

    store.update_session(sid, {
        "negativeStreak": streak,
        "category": result.get("category", session.get("category")),
        "escalated": final_esc or session.get("escalated", False),
        "status": "escalated" if final_esc else session.get("status", "open"),
    })

    meta = {
        "category": result.get("category", "GENERAL"),
        "sentiment": sentiment,
        "shouldEscalate": final_esc,
        "escalationReason": final_reason,
        "suggestedActions": result.get("suggestedActions", []),
        "quickReplies": result.get("quickReplies", []),
        "confidence": result.get("confidence", 1.0),
    }
    store.add_message(sid, "assistant", result["reply"], meta)

    return jsonify({"reply": result["reply"], "meta": meta, "session": store.get_session(sid)})

@app.route("/api/chat/<sid>/escalate", methods=["POST"])
def escalate(sid):
    body = request.get_json(force=True) or {}
    session = store.get_session(sid)
    if not session: return jsonify({"error": "Not found"}), 404
    store.update_session(sid, {"escalated": True, "status": "escalated"})
    msg = (f"Your conversation has been escalated to a human agent.\n"
           f"Ticket: {session['ticketId']} — average wait 3–5 min.")
    store.add_message(sid, "assistant", msg, {"isSystemMessage": True})
    return jsonify({"ok": True, "session": store.get_session(sid)})

@app.route("/api/chat/<sid>/resolve", methods=["POST"])
def resolve(sid):
    session = store.get_session(sid)
    if not session: return jsonify({"error": "Not found"}), 404
    store.update_session(sid, {"status": "resolved"})
    store.add_message(sid, "assistant",
        "Conversation resolved. Thank you for contacting TechFlow Support!",
        {"isSystemMessage": True})
    return jsonify({"ok": True, "session": store.get_session(sid)})

# ── Config helpers ─────────────────────────────────────────────────────────
CONFIG_PATH = "data/config.json"

def _load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH) as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def _save_config(cfg):
    os.makedirs("data", exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f, indent=2)

# ── Boot ───────────────────────────────────────────────────────────────────
import subprocess

def _clear_port_5000():
    try:
        # Auto-kill old instances holding port 5000 to prevent zombie processes
        import os
        if os.name == 'nt':
            res = subprocess.check_output("netstat -ano | findstr :5000", shell=True).decode()
            for line in res.split('\n'):
                if "LISTENING" in line:
                    pid = line.strip().split()[-1]
                    subprocess.run(f"taskkill /F /PID {pid}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run("fuser -k 5000/tcp", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

if __name__ == "__main__":
    _clear_port_5000()
    import time; time.sleep(0.5) # Give the OS half a second to release the socket
    os.makedirs("data", exist_ok=True)

    # Load from config.py first, fall back to data/config.json
    cfg = _load_config()
    try:
        import config as _cfg
        if _cfg.API_KEY and _cfg.API_KEY != "your-api-key-here":
            cfg["api_key"]  = _cfg.API_KEY
            cfg["provider"] = _cfg.AI_PROVIDER
            _save_config(cfg)
            print(f"\n  Provider : {_cfg.AI_PROVIDER.upper()}")
            print(f"  Key      : ••••{_cfg.API_KEY[-4:]}")
    except ImportError:
        pass

    ai.reload(cfg)
    print("\n  Replica is running →  http://localhost:5000\n")
    app.run(host="0.0.0.0", port=5000, debug=False)