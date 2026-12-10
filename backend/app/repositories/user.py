import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession):
        super().__init__(User, session)

    async def get_by_name(self, name: str) -> User | None:
        """Fetches a user by their name."""
        result = await self.session.execute(select(User).filter(User.name == name))
        return result.scalars().first()

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        """Fetches a user by their UUID."""
        result = await self.session.execute(select(User).filter(User.id == user_id))
        return result.scalars().first()
