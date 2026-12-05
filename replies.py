"""Offline preset replies for Aquaria's chat."""

import re


def generate_reply(message: str) -> str:
    if re.search(r"\b(tired|sleepy|exhausted|worn out)\b", message, re.IGNORECASE):
        return "It's okay to rest, friend. Take a breath and give yourself a little time."
    if re.search(r"\b(study|studying|studies|homework|revision|exam|exams)\b", message, re.IGNORECASE):
        return "One small step at a time. Pick a tiny goal to start with. I'm cheering for you!"
    if re.search(r"\b(hi|hello|hey|good morning|good evening)\b", message, re.IGNORECASE):
        return "Hi, friend! I'm happy you're here."
    return "Thanks for sharing that with me, friend. I'm glad to keep you company."
