from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.models.memory import Memory
from app.prompts.loader import load_prompt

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

        current_content = load_prompt("user_context").format(
            transcript=transcript,
            emotion_desc=emotion_desc,
            level=level,
            decision_text=decision_text,
        )
        messages.append(HumanMessage(content=current_content))
        
        return messages
