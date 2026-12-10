"""
Prompt exports for Emotion Guardian.

Loads prompt text from versioned files under `app/prompts/<PROMPT_VERSION>/`.
"""
from app.prompts.loader import load_prompt

EMOTION_GUARDIAN_SYSTEM_PROMPT: str = load_prompt("system_prompt")
