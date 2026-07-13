from app.schemas.decision import DecisionResult

class DecisionEngine:
    """
    Deterministic rules engine to evaluate emotion levels and output strict decisions.
    Bypasses the LLM for system-level punishments.
    """

    def evaluate(self, anger_level: int | None) -> DecisionResult:
        if anger_level is None or anger_level <= 2:
            return DecisionResult(
                warning_level=0,
                punishment_type="none",
                reward_type="positive_reinforcement" if anger_level and anger_level == 1 else "none",
                system_action="proceed_to_llm",
                reasoning=f"Anger level {anger_level} is within acceptable limits."
            )
        
        elif anger_level == 3:
            return DecisionResult(
                warning_level=1,
                punishment_type="none",
                reward_type="none",
                system_action="proceed_to_llm",
                reasoning="Anger level 3 requires a mild warning."
            )
        
        elif anger_level == 4:
            return DecisionResult(
                warning_level=2,
                punishment_type="warning_message",
                reward_type="none",
                system_action="proceed_to_llm",
                reasoning="Anger level 4 requires a stern warning."
            )
        
        else:
            # Level 5
            return DecisionResult(
                warning_level=3,
                punishment_type="refusal",
                reward_type="none",
                system_action="block_llm",
                system_message="Your anger level is too high. I will not respond to you in this state.",
                reasoning="Anger level 5 triggers immediate refusal and bypasses the LLM."
            )
