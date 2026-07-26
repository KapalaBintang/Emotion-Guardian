import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.memory import Memory
from app.repositories.base import BaseRepository

class MemoryRepository(BaseRepository[Memory]):
    def __init__(self, session: AsyncSession):
        super().__init__(Memory, session)

    async def get_by_conversation(self, conversation_id: uuid.UUID) -> list[Memory]:
        """Fetches all memories (turns) for a specific conversation, ordered by time."""
        result = await self.session.execute(
            select(Memory)
            .filter(Memory.conversation_id == conversation_id)
            .order_by(Memory.timestamp.asc())
        )
        return list(result.scalars().all())
