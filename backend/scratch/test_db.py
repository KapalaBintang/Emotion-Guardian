import asyncio
import uuid
from app.core.database import AsyncSessionLocal
from sqlalchemy import text

async def main():
    async with AsyncSessionLocal() as session:
        res = await session.execute(text('SELECT * FROM users'))
        print('Users:', res.all())

asyncio.run(main())
