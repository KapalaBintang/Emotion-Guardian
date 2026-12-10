import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.repositories.base import BaseRepository


class ConversationRepository(BaseRepository[Conversation]):
    def __init__(self, session: AsyncSession):
        super().__init__(Conversation, session)

    async def get_active_for_user(self, user_id: uuid.UUID) -> Conversation | None:
        """Fetches the currently active conversation for a user."""
        result = await self.session.execute(
            select(Conversation)
            .filter(Conversation.user_id == user_id, Conversation.status == "active")
            .order_by(Conversation.start_time.desc())
        )
        return result.scalars().first()
