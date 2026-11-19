import asyncio
from app.db.base import Base
import app.db.models  # registers ORM models
from app.db.session import engine

async def main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Created/verified tables:", ", ".join(sorted(Base.metadata.tables)))
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
