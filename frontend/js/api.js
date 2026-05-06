/* js/api.js — thin wrapper around the Flask API */

const API = {
  async getSessions() {
    const r = await fetch("/api/sessions");
    return r.json();
  },
  async newSession() {
    const r = await fetch("/api/sessions", { method: "POST" });
    return r.json();
  },
  async deleteSession(sid) {
    await fetch(`/api/sessions/${sid}`, { method: "DELETE" });
  },
  async sendMessage(sid, message) {
    const r = await fetch(`/api/chat/${sid}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    return r.json();
  },
  async escalate(sid) {
    const r = await fetch(`/api/chat/${sid}/escalate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" }, body: "{}"
    });
    return r.json();
  },
  async resolve(sid) {
    const r = await fetch(`/api/chat/${sid}/resolve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" }, body: "{}"
    });
    return r.json();
  },
};
