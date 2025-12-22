from fastapi import FastAPI
from app.db import SessionLocal
from app.queries import pois_within_radius

app = FastAPI()

@app.get("/nearby")
def nearby(lon: float, lat: float, meters: int = 500):
    db = SessionLocal()
    rows = pois_within_radius(db, lon, lat, meters)
    return [{"id": r.id, "name": r.name} for r in rows]
