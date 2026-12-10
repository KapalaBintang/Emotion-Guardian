import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.memory import Memory
from app.repositories.base import BaseRepository


class MemoryRepository(BaseRepository[Memory]):
    def __init__(self, session: AsyncSession):
        super().__init__(Memory, session)

    async def get_by_conversation(self, conversation_id: uuid.UUID, limit: int = 20) -> list[Memory]:
        """Fetches the latest `limit` memories for a specific conversation, returned in chronological order."""
        result = await self.session.execute(
            select(Memory)
            .filter(Memory.conversation_id == conversation_id)
            .order_by(Memory.timestamp.desc())
            .limit(limit)
        )
        memories = list(result.scalars().all())
        memories.reverse()
        return memories
