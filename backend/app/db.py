from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.models import Base

DATABASE_URL = "postgresql+psycopg_async://gisuser:gispass@localhost:5432/gisdb"

async_engine = create_async_engine(DATABASE_URL)

async def create_models():
    with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

create_models()
SessionLocal = sessionmaker(bind=async_engine, class_=AsyncSession, echo=True)



