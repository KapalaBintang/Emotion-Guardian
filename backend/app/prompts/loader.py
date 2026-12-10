"""
Versioned prompt loader for Emotion Guardian.

Prompts live as plain text templates under `app/prompts/<version>/<name>.txt`
so prompt iterations can be reviewed in git diffs, pinned via PROMPT_VERSION,
and evaluated independently from application code.
"""
from functools import lru_cache
from pathlib import Path

from app.core.config import get_settings

PROMPTS_ROOT = Path(__file__).resolve().parent


@lru_cache(maxsize=16)
def load_prompt(name: str, version: str | None = None) -> str:
    """Loads a versioned prompt template by name (without .txt extension)."""
    resolved_version = version or get_settings().prompt_version
    prompt_path = PROMPTS_ROOT / resolved_version / f"{name}.txt"
    if not prompt_path.is_file():
        raise FileNotFoundError(
            f"Prompt '{name}' not found for version '{resolved_version}' at {prompt_path}"
        )
    return prompt_path.read_text(encoding="utf-8").strip()
