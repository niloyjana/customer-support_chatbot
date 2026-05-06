"""
backend/core/ai_client.py
Supports Anthropic, OpenAI, Gemini, and Groq via stdlib urllib only.
"""
import json, urllib.request, urllib.error

SYSTEM_PROMPT = """You are "Replica", a professional AI customer support agent for ARIA.

PRODUCT KNOWLEDGE:
- ARIA Basic: $9/mo — 5 projects, 2 users, 5GB storage
- ARIA Pro: $29/mo — unlimited projects, 10 users, 50GB storage
- ARIA Enterprise: $99/mo — SSO, custom domains, 24/7 priority support
- Integrations: Slack, GitHub, Jira, Zapier, Salesforce
- Support hours: Mon–Fri 9am–6pm EST | support@aria.io

IMPORTANT: Respond ONLY with valid raw JSON — no markdown, no fences, no preamble.

RESPONSE FORMAT:
{
  "reply": "Your warm helpful response",
  "category": "BILLING|TECHNICAL|ACCOUNT|GENERAL|COMPLAINT|ESCALATION_REQUEST|FAQ",
  "sentiment": "POSITIVE|NEUTRAL|NEGATIVE|FRUSTRATED",
  "shouldEscalate": false,
  "escalationReason": null,
  "suggestedActions": ["action1"],
  "quickReplies": ["Quick reply 1", "Quick reply 2", "Quick reply 3"],
  "confidence": 0.95
}

GUIDELINES:
- Be warm, professional, and empathetic
- For billing: ask for account email and invoice number
- For technical: ask for error message, steps, browser/OS
- Never fabricate account data
- If FRUSTRATED or NEGATIVE 2+ times, proactively offer human handoff
- Always include 2-3 quickReplies"""


def _post(url, headers, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={
        "Content-Type": "application/json", 
        "User-Agent": "ReplicaAI/1.0",
        **headers}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


import re

def _parse(raw):
    txt = str(raw).strip()
    # Try to extract a JSON block if preamble exists
    match = re.search(r'\{.*\}', txt, re.DOTALL)
    if match:
        txt = match.group(0)
    try:
        return json.loads(txt)
    except Exception:
        return {"reply": txt, "category": "GENERAL", "sentiment": "NEUTRAL",
                "shouldEscalate": False, "escalationReason": None,
                "suggestedActions": [], "quickReplies": [], "confidence": 0.5}


class AIClient:
    def __init__(self):
        self.provider = "anthropic"
        self.api_key = ""

    def reload(self, cfg: dict):
        self.provider = cfg.get("provider", "anthropic").lower()
        self.api_key = cfg.get("api_key", "")

    def send(self, messages: list) -> dict:
        if not self.api_key:
            raise RuntimeError("No API key set. Please update your API_KEY in config.py.")
        if self.provider == "anthropic":
            return self._anthropic(messages)
        elif self.provider == "openai":
            return self._openai(messages)
        elif self.provider == "gemini":
            return self._gemini(messages)
        elif self.provider == "groq":
            return self._groq(messages)
        else:
            raise RuntimeError(f"Unknown provider '{self.provider}'")

    def _anthropic(self, messages):
        res = _post("https://api.anthropic.com/v1/messages",
            {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
            {"model": "claude-opus-4-5", "max_tokens": 1024,
             "system": SYSTEM_PROMPT, "messages": messages})
        return _parse(res["content"][0]["text"])

    def _openai(self, messages):
        res = _post("https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {self.api_key}"},
            {"model": "gpt-4o-mini", "max_tokens": 1024,
             "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages})
        return _parse(res["choices"][0]["message"]["content"])

    def _gemini(self, messages):
        contents = [{"role": "model" if m["role"] == "assistant" else "user",
                     "parts": [{"text": m["content"]}]} for m in messages]
        res = _post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}",
            {},
            {"system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
             "contents": contents,
             "generationConfig": {"maxOutputTokens": 1024, "temperature": 0.7}})
        return _parse(res["candidates"][0]["content"]["parts"][0]["text"])

    def _groq(self, messages):
        res = _post("https://api.groq.com/openai/v1/chat/completions",
            {"Authorization": f"Bearer {self.api_key}"},
            {"model": "llama-3.1-8b-instant", "max_tokens": 1024,
             "response_format": {"type": "json_object"},
             "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages})
        return _parse(res["choices"][0]["message"]["content"])

