# Replica — AI Customer Support Chatbot

Python + Flask backend · HTML/CSS/JS glassmorphism frontend
Light blue & white UI · Works with Anthropic, OpenAI, or Gemini

---

## Setup & Run

```bash
# 1. Install dependency (only Flask needed)
pip install flask

# 2. Start the server
python server.py

# 3. Open in browser
http://localhost:5000
```

On first launch a Settings modal opens — paste your API key there.
It's saved to `data/config.json` on the server.

---

## Project Structure

```
replica/
├── server.py                  ← Flask app + all API routes
├── requirements.txt
├── data/
│   ├── config.json            ← API key + provider (auto-created)
│   └── sessions.json          ← Chat history (auto-created)
├── backend/
│   └── core/
│       ├── ai_client.py       ← Anthropic / OpenAI / Gemini via urllib
│       ├── session_store.py   ← JSON persistence
│       └── escalation.py      ← Keyword + streak escalation
└── frontend/
    ├── index.html
    ├── css/style.css          ← Glassmorphism light blue/white theme
    └── js/
        ├── api.js             ← fetch() wrappers
        ├── render.js          ← DOM builders
        └── app.js             ← Main controller
```

---

## Supported AI Providers

| Provider  | Key env name       | Model used         |
|-----------|--------------------|--------------------|
| Anthropic | ANTHROPIC_API_KEY  | claude-opus-4-5    |
| OpenAI    | OPENAI_API_KEY     | gpt-4o-mini        |
| Gemini    | GEMINI_API_KEY     | gemini-1.5-flash   |

Switch provider in the Settings modal at any time.

---

## Features

- Glassmorphism UI — light blue + white palette, animated orbs
- Multi-session chat history (persisted to JSON)
- Query classification: BILLING / TECHNICAL / ACCOUNT / GENERAL / COMPLAINT
- Sentiment detection + auto-escalation after 2 negative messages
- Suggested action chips + quick reply buttons
- Settings modal — paste any API key, pick provider, no restart needed
- Escalation banner + ticket ID
- Typing indicator, date separators, confidence scores
