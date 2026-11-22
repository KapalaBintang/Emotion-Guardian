from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, BaseMessage
from app.models.memory import Memory

BANNED_CANNED_SNIPPETS = [
    "aku di sini untuk mendengarkan",
    "ada yang ingin kamu sampaikan",
    "tarik napas dalam-dalam sebentar",
    "good baseline to notice",
]

class ConversationContextBuilder:
    """
    Builds the context window for the LLM by combining the system prompt,
    the short-term conversation history, and the current contextualized user message.
    """

    @staticmethod
    def build_messages(
        system_prompt: str,
        history: list[Memory],
        transcript: str,
        emotion: str,
        level: int,
        decision_text: str
    ) -> list[BaseMessage]:
        messages: list[BaseMessage] = [SystemMessage(content=system_prompt)]
        
        # Reconstruct the conversation flow (filtering out stale canned AI responses)
        last_ai_content = None
        for mem in history:
            if mem.role == "user":
                messages.append(HumanMessage(content=mem.content))
            elif mem.role == "ai":
                content_lower = mem.content.lower()
                is_canned = any(snippet in content_lower for snippet in BANNED_CANNED_SNIPPETS)
                if not is_canned and mem.content != last_ai_content:
                    messages.append(AIMessage(content=mem.content))
                    last_ai_content = mem.content
                
        # Append the current interaction context
        emotion_desc = emotion
        if level >= 2 and emotion == "neutral":
            emotion_desc = "mild tension / frustration"

        current_content = (
            f"User says: \"{transcript}\"\n\n"
            f"[Internal Observation: Detected Emotion: {emotion_desc}, Anger Level: {level}/5. "
            f"System Guidance: {decision_text}. "
            f"Instruction: Respond directly and conversationally to the user in natural Indonesian. "
            f"Answer their questions, give the requested advice or names, or react meaningfully. "
            f"Do NOT give generic canned lines like 'Aku di sini untuk mendengarkan' or 'Tarik napas' unless they are in severe rage.]"
        )
        messages.append(HumanMessage(content=current_content))
        
        return messages
