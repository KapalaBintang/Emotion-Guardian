from pydantic import BaseModel


class DecisionResult(BaseModel):
    warning_level: int       # 0 (none), 1 (mild), 2 (moderate), 3 (severe)
    punishment_type: str     # "none", "warning_message", "refusal", "timeout"
    reward_type: str         # "none", "positive_reinforcement"
    system_action: str       # "proceed_to_llm", "block_llm"
    system_message: str | None = None # Hardcoded message if block_llm is triggered
    reasoning: str           # Deterministic explanation (e.g., "Anger level 5 detected")
