from fastapi import FastAPI, Depends
from contextlib import asynccontextmanager
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal, create_models
from app.queries import pois_within_radius
from app.models import BangladeshDemographics


async def get_db():
    """Dependency to get database session"""
    async with SessionLocal() as session:
        yield session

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


# Bangladesh Demographics Endpoints

@app.get("/demographics/divisions")
async def get_divisions(db: AsyncSession = Depends(get_db)):
    """Get all divisions with population data"""
    result = await db.execute(
        select(BangladeshDemographics)
        .where(BangladeshDemographics.admin_level == 1)
        .order_by(BangladeshDemographics.total_population.desc())
    )
    divisions = result.scalars().all()

    return [
        {
            "name": div.adm1_name,
            "code": div.adm1_pcode,
            "population": div.total_population,
            "male_population": div.male_population,
            "female_population": div.female_population,
            "density": div.population_density
        }
        for div in divisions
    ]


@app.get("/demographics/divisions/{division_name}/districts")
async def get_districts(division_name: str, db: AsyncSession = Depends(get_db)):
    """Get all districts in a specific division"""
    result = await db.execute(
        select(BangladeshDemographics)
        .where(
            BangladeshDemographics.admin_level == 2,
            BangladeshDemographics.adm1_name == division_name
        )
        .order_by(BangladeshDemographics.total_population.desc())
    )
    districts = result.scalars().all()

    return [
        {
            "name": dist.adm2_name,
            "code": dist.adm2_pcode,
            "division": dist.adm1_name,
            "population": dist.total_population,
            "male_population": dist.male_population,
            "female_population": dist.female_population,
            "density": dist.population_density
        }
        for dist in districts
    ]


@app.get("/demographics/districts/{district_name}/upazilas")
async def get_upazilas(district_name: str, db: AsyncSession = Depends(get_db)):
    """Get all upazilas in a specific district"""
    result = await db.execute(
        select(BangladeshDemographics)
        .where(
            BangladeshDemographics.admin_level == 3,
            BangladeshDemographics.adm2_name == district_name
        )
        .order_by(BangladeshDemographics.total_population.desc())
    )
    upazilas = result.scalars().all()

    return [
        {
            "name": upazila.adm3_name,
            "code": upazila.adm3_pcode,
            "district": upazila.adm2_name,
            "division": upazila.adm1_name,
            "population": upazila.total_population,
            "male_population": upazila.male_population,
            "female_population": upazila.female_population,
            "density": upazila.population_density
        }
        for upazila in upazilas
    ]


@app.get("/demographics/geojson")
async def get_geojson(admin_level: int = 1, db: AsyncSession = Depends(get_db)):
    """Get demographic data as GeoJSON

    Args:
        admin_level: 1=Divisions, 2=Districts, 3=Upazilas
    """
    query = text("""
        SELECT jsonb_build_object(
            'type', 'FeatureCollection',
            'features', jsonb_agg(feature)
        ) as geojson
        FROM (
            SELECT jsonb_build_object(
                'type', 'Feature',
                'properties', jsonb_build_object(
                    'name', CASE
                        WHEN admin_level = 1 THEN adm1_name
                        WHEN admin_level = 2 THEN adm2_name
                        WHEN admin_level = 3 THEN adm3_name
                    END,
                    'code', CASE
                        WHEN admin_level = 1 THEN adm1_pcode
                        WHEN admin_level = 2 THEN adm2_pcode
                        WHEN admin_level = 3 THEN adm3_pcode
                    END,
                    'population', total_population,
                    'male_population', male_population,
                    'female_population', female_population,
                    'density', population_density,
                    'admin_level', admin_level
                ),
                'geometry', ST_AsGeoJSON(geom)::jsonb
            ) as feature
            FROM bangladesh_demographics
            WHERE admin_level = :admin_level
        ) features
    """)

    result = await db.execute(query, {"admin_level": admin_level})
    geojson = result.scalar()

    return geojson