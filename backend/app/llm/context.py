from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, BaseMessage
from app.models.memory import Memory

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
        
        # Reconstruct the conversation flow
        for mem in history:
            if mem.role == "user":
                messages.append(HumanMessage(content=mem.content))
            elif mem.role == "ai":
                messages.append(AIMessage(content=mem.content))
                
        # Append the current interaction context
        current_content = (
            f"User Transcript: {transcript}\n"
            f"Detected Emotion: {emotion}\n"
            f"Anger Level: {level}\n"
            f"Decision Context: {decision_text}"
        )
        messages.append(HumanMessage(content=current_content))
        
        return messages
