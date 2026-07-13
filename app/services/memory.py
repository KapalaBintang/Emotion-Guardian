import uuid
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.conversation import Conversation
from app.models.emotion_event import EmotionEvent
from app.models.memory import Memory

from app.repositories.user import UserRepository
from app.repositories.conversation import ConversationRepository
from app.repositories.emotion_event import EmotionEventRepository
from app.repositories.memory import MemoryRepository

class MemoryService:
    """
    Coordinates database operations for user interactions, memory storage, 
    and conversation tracking using the Repository pattern.
    """
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)
        self.conversation_repo = ConversationRepository(session)
        self.emotion_repo = EmotionEventRepository(session)
        self.memory_repo = MemoryRepository(session)

    async def get_or_create_user(self, name: str) -> User:
        """Fetches a user by name or creates them if they don't exist."""
        user = await self.user_repo.get_by_name(name)
        if not user:
            user = User(name=name)
            self.user_repo.add(user)
            await self.session.commit()
            await self.session.refresh(user)
        return user

    async def get_active_conversation(self, user_id: uuid.UUID) -> Conversation:
        """Gets the active conversation for a user or starts a new one."""
        conv = await self.conversation_repo.get_active_for_user(user_id)
        if not conv:
            conv = Conversation(user_id=user_id)
            self.conversation_repo.add(conv)
            await self.session.commit()
            await self.session.refresh(conv)
        return conv

    async def log_interaction(
        self, 
        conversation_id: uuid.UUID, 
        user_text: str, 
        ai_text: str, 
        emotion_label: str, 
        anger_level: int
    ) -> None:
        """
        Logs a full interaction cycle: the emotion event, the user's transcript, 
        and the AI's response.
        """
        # 1. Log emotion event
        event = EmotionEvent(
            conversation_id=conversation_id,
            emotion_label=emotion_label,
            anger_level=anger_level
        )
        self.emotion_repo.add(event)

        # 2. Log User Memory
        user_memory = Memory(
            conversation_id=conversation_id,
            role="user",
            content=user_text
        )
        self.memory_repo.add(user_memory)

        # 3. Log AI Memory
        ai_memory = Memory(
            conversation_id=conversation_id,
            role="ai",
            content=ai_text
        )
        self.memory_repo.add(ai_memory)

        await self.session.commit()

    async def get_conversation_history(self, conversation_id: uuid.UUID) -> list[Memory]:
        """Retrieves all memory turns for a specific conversation."""
        return await self.memory_repo.get_by_conversation(conversation_id)
