from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.models import Base
from app.config import settings

# Get database URL from settings
DATABASE_URL = settings.get_database_url()

async_engine = create_async_engine(DATABASE_URL)

async def create_models():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

SessionLocal = sessionmaker(bind=async_engine, class_=AsyncSession)



