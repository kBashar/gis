"""
Example queries for Bangladesh demographics data
"""
import asyncio
from sqlalchemy import select, func, text
from app.db import SessionLocal
from app.models import BangladeshDemographics


async def get_all_divisions():
    """Get all divisions with their population"""
    async with SessionLocal() as session:
        result = await session.execute(
            select(BangladeshDemographics)
            .where(BangladeshDemographics.admin_level == 1)
            .order_by(BangladeshDemographics.total_population.desc())
        )
        divisions = result.scalars().all()

        print("\nDivisions (Admin Level 1):")
        print("-" * 80)
        print(f"{'Division':<25} {'Population':>15} {'Density (per sq km)':>20}")
        print("-" * 80)
        for div in divisions:
            print(f"{div.adm1_name:<25} {div.total_population:>15,} {div.population_density:>20,.2f}")


async def get_districts_by_division(division_name: str):
    """Get all districts in a specific division"""
    async with SessionLocal() as session:
        result = await session.execute(
            select(BangladeshDemographics)
            .where(
                BangladeshDemographics.admin_level == 2,
                BangladeshDemographics.adm1_name == division_name
            )
            .order_by(BangladeshDemographics.total_population.desc())
        )
        districts = result.scalars().all()

        print(f"\nDistricts in {division_name} Division:")
        print("-" * 80)
        print(f"{'District':<25} {'Population':>15} {'Density (per sq km)':>20}")
        print("-" * 80)
        for dist in districts:
            print(f"{dist.adm2_name:<25} {dist.total_population:>15,} {dist.population_density:>20,.2f}")


async def get_top_densely_populated_upazilas(limit: int = 10):
    """Get the most densely populated upazilas"""
    async with SessionLocal() as session:
        result = await session.execute(
            select(BangladeshDemographics)
            .where(BangladeshDemographics.admin_level == 3)
            .order_by(BangladeshDemographics.population_density.desc())
            .limit(limit)
        )
        upazilas = result.scalars().all()

        print(f"\nTop {limit} Most Densely Populated Upazilas:")
        print("-" * 100)
        print(f"{'Upazila':<25} {'District':<20} {'Population':>15} {'Density':>20}")
        print("-" * 100)
        for upazila in upazilas:
            print(f"{upazila.adm3_name:<25} {upazila.adm2_name:<20} {upazila.total_population:>15,} {upazila.population_density:>20,.2f}")


async def get_statistics():
    """Get overall statistics"""
    async with SessionLocal() as session:
        # Country level stats
        result = await session.execute(
            select(
                func.sum(BangladeshDemographics.total_population).label('total_pop'),
                func.sum(BangladeshDemographics.male_population).label('total_male'),
                func.sum(BangladeshDemographics.female_population).label('total_female'),
                func.avg(BangladeshDemographics.population_density).label('avg_density')
            )
            .where(BangladeshDemographics.admin_level == 3)  # Use upazila level for accurate totals
        )
        stats = result.first()

        print("\nBangladesh Demographics Statistics (2022):")
        print("=" * 60)
        print(f"Total Population:      {stats.total_pop:>15,}")
        print(f"Male Population:       {stats.total_male:>15,}")
        print(f"Female Population:     {stats.total_female:>15,}")
        print(f"Average Density:       {stats.avg_density:>15,.2f} per sq km")
        print("=" * 60)


async def get_geojson_example(admin_level: int = 1):
    """Example of getting GeoJSON output"""
    async with SessionLocal() as session:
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
                        'population', total_population,
                        'density', population_density,
                        'admin_level', admin_level
                    ),
                    'geometry', ST_AsGeoJSON(geom)::jsonb
                ) as feature
                FROM bangladesh_demographics
                WHERE admin_level = :admin_level
            ) features
        """)

        result = await session.execute(query, {"admin_level": admin_level})
        geojson = result.scalar()

        print(f"\nGeoJSON output for admin level {admin_level}:")
        print(f"(Showing first 500 characters)")
        print("-" * 60)
        geojson_str = str(geojson)[:500]
        print(geojson_str + "...")


async def main():
    """Run example queries"""
    print("=" * 100)
    print("Bangladesh Demographics Data - Example Queries")
    print("=" * 100)

    await get_statistics()
    await get_all_divisions()
    await get_districts_by_division("Dhaka")
    await get_top_densely_populated_upazilas(10)
    await get_geojson_example(1)

    print("\n" + "=" * 100)
    print("Query examples completed!")
    print("=" * 100)


if __name__ == "__main__":
    asyncio.run(main())
