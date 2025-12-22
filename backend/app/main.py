from fastapi import FastAPI
from contextlib import asynccontextmanager

from app.db import SessionLocal, create_models
from app.queries import pois_within_radius

async def initialize_database():
    await create_models()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await initialize_database()
    yield

app = FastAPI(lifespan=lifespan)


@app.get("/nearby")
def nearby(lon: float, lat: float, meters: int = 500):
    db = SessionLocal()
    rows = pois_within_radius(db, lon, lat, meters)
    return [{"id": r.id, "name": r.name} for r in rows]


@app.get("/")
def root():
    return "hello world"