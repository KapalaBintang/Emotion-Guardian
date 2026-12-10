"""
Unit tests for versioned prompt loading.
"""
import pytest

from app.prompts.emotion import EMOTION_GUARDIAN_SYSTEM_PROMPT
from app.prompts.loader import load_prompt


def test_load_v1_system_prompt():
    text = load_prompt("system_prompt", version="v1")
    assert "Emotion Guardian" in text
    assert "asterisks" in text
    assert EMOTION_GUARDIAN_SYSTEM_PROMPT == text


def test_load_v1_user_context_template_renders():
    rendered = load_prompt("user_context", version="v1").format(
        transcript="Hello",
        emotion_desc="neutral",
        level=1,
        decision_text="None",
    )
    assert 'User says: "Hello"' in rendered
    assert "Anger Level: 1/5" in rendered


def test_load_unknown_version_raises_file_not_found():
    with pytest.raises(FileNotFoundError):
        load_prompt("system_prompt", version="v999")
