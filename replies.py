"""Clearly labelled, deterministic replies when no language model is used."""

import re


def generate_reply(message):
    if re.search(r"\b(sad|upset|lonely|worried|anxious|scared)\b", message, re.I):
        return "That sounds difficult. Would talking to someone you trust help? I'm using preset replies right now, so my responses are limited."
    if re.search(r"\b(tired|sleepy|exhausted|worn out)\b", message, re.I):
        return "It's okay to take a break. Would a short pause help before your next step?"
    if re.search(r"\b(study|studying|homework|revision|exam|exams)\b", message, re.I):
        return "Pick one small task to start with. You can use 'Celebrate a completed goal' when you're done."
    if re.search(r"\b(hi|hello|hey)\b", message, re.I):
        return "Hello! I'm here to keep you company. Switch to Local AI for open-ended conversations."
    return "I'm using a small set of preset replies. Enable Local AI in Settings for a fuller conversation."
