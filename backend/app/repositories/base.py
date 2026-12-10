import uuid
from typing import Generic, Type, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import Base

ModelType = TypeVar("ModelType", bound=Base)

class BaseRepository(Generic[ModelType]):
    """
    Generic repository providing basic CRUD operations for SQLAlchemy models.
    """
    def __init__(self, model: Type[ModelType], session: AsyncSession):
        self.model = model
        self.session = session

    async def get_by_id(self, obj_id: uuid.UUID) -> ModelType | None:
        """Fetches a single record by its UUID."""
        result = await self.session.execute(select(self.model).filter(self.model.id == obj_id))
        return result.scalars().first()

    async def get_all(self) -> list[ModelType]:
        """Fetches all records for this model."""
        result = await self.session.execute(select(self.model))
        return list(result.scalars().all())

    def add(self, obj: ModelType) -> None:
        """Adds a new object to the session (must be committed later)."""
        self.session.add(obj)

    async def delete(self, obj: ModelType) -> None:
        """Deletes an object from the session (must be committed later)."""
        await self.session.delete(obj)
