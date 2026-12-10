import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.emotion_event import EmotionEvent
from app.repositories.base import BaseRepository


class EmotionEventRepository(BaseRepository[EmotionEvent]):
    def __init__(self, session: AsyncSession):
        super().__init__(EmotionEvent, session)

    async def get_by_conversation(self, conversation_id: uuid.UUID) -> list[EmotionEvent]:
        """Fetches all emotion events for a conversation."""
        result = await self.session.execute(
            select(EmotionEvent)
            .filter(EmotionEvent.conversation_id == conversation_id)
            .order_by(EmotionEvent.timestamp.asc())
        )
        return list(result.scalars().all())
