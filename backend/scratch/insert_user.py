import asyncio
import uuid
from datetime import datetime, timezone
from app.core.database import AsyncSessionLocal
from app.models.user import User

async def main():
    async with AsyncSessionLocal() as session:
        new_user = User(
            id=uuid.UUID('3fa85f64-5717-4562-b3fc-2c963f66afa6'),
            name="Test User Swagger",
            created_at=datetime.now(timezone.utc)
        )
        session.add(new_user)
        try:
            await session.commit()
            print("User added successfully to the local database!")
        except Exception as e:
            print("Error:", e)

asyncio.run(main())
