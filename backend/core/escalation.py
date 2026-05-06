"""
backend/core/escalation.py
Keyword and streak-based escalation detection.
"""

TRIGGERS = [
    "speak to a human", "talk to a person", "human agent", "real person",
    "talk to someone", "get me a manager", "supervisor", "legal action",
    "lawyer", "sue", "refund immediately", "this is unacceptable",
    "worst service", "i want to complain", "escalate", "transfer me",
]

URGENT = ["urgent", "emergency", "asap", "critical", "down", "outage"]


def check_escalation(message: str, streak: int = 0):
    lower = message.lower()
    for t in TRIGGERS:
        if t in lower:
            return True, f"Customer requested: '{t}'"
    if streak >= 2:
        return True, "Sustained frustration detected."
    return False, None
