"""
backend/core/session_store.py
JSON-file backed session persistence.
"""
import json, os, uuid, random, string
from datetime import datetime


def _ticket():
    return "TKT-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


class SessionStore:
    def __init__(self, path="data/sessions.json"):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self._data = self._load()

    def _load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path) as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save(self):
        with open(self.path, "w") as f:
            json.dump(self._data, f, indent=2)

    def new_session(self):
        sid = str(uuid.uuid4())
        self._data[sid] = {
            "id": sid,
            "ticketId": _ticket(),
            "title": "New conversation",
            "messages": [],
            "status": "open",
            "escalated": False,
            "category": "GENERAL",
            "negativeStreak": 0,
            "createdAt": datetime.now().isoformat(),
        }
        self._save()
        return self._data[sid]

    def get_session(self, sid):
        return self._data.get(sid)

    def all_sessions(self):
        return sorted(self._data.values(),
                      key=lambda s: s.get("createdAt", ""), reverse=True)

    def delete_session(self, sid):
        self._data.pop(sid, None)
        self._save()

    def update_session(self, sid, updates: dict):
        if sid in self._data:
            self._data[sid].update(updates)
            self._save()

    def add_message(self, sid, role, content, meta=None):
        if sid not in self._data:
            return
        msg = {
            "id": str(uuid.uuid4())[:8],
            "role": role,
            "content": content,
            "meta": meta or {},
            "timestamp": datetime.now().isoformat(),
        }
        self._data[sid]["messages"].append(msg)
        # Auto-title from first user message
        if role == "user" and len(self._data[sid]["messages"]) == 1:
            self._data[sid]["title"] = content[:50] + ("…" if len(content) > 50 else "")
        self._save()
        return msg

    def api_history(self, sid):
        s = self._data.get(sid, {})
        return [{"role": m["role"], "content": m["content"]}
                for m in s.get("messages", [])
                if m["role"] in ("user", "assistant")]
