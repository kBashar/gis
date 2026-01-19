"""
Script to download and import Bangladesh demographic data from HDX
"""
import asyncio
import os
import zipfile
from pathlib import Path
import requests
import geopandas as gpd
import pandas as pd
from sqlalchemy import text
from shapely.geometry import shape

from app.db import async_engine, create_models
from app.models import BangladeshDemographics


# HDX dataset URLs
ADMIN_BOUNDARIES_URL = "https://data.humdata.org/dataset/cod-ab-bgd"
POPULATION_STATS_URL = "https://data.humdata.org/dataset/cod-ps-bgd"

# Direct download links (these need to be updated with actual resource URLs)
BOUNDARIES_DOWNLOAD = "https://data.humdata.org/dataset/b29b8e47-cfb8-49b9-a91a-3f2c13a8b96b/resource/ef6d4856-c53c-49f4-b38b-63c63c7d6097/download/bgd_adm_bbs_20201113_shp.zip"
POPULATION_DOWNLOAD = "https://data.humdata.org/dataset/b29b8e47-cfb8-49b9-a91a-3f2c13a8b96b/resource/c37b0dff-82df-4e16-bb24-3aef0e1f2877/download/bgd_admpop_adm3_2022.xlsx"

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def download_file(url: str, filename: str) -> Path:
    """Download a file from URL"""
    filepath = DATA_DIR / filename

    if filepath.exists():
        print(f"File {filename} already exists, skipping download")
        return filepath

    print(f"Downloading {filename}...")
    response = requests.get(url, stream=True)
    response.raise_for_status()

    with open(filepath, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    print(f"Downloaded {filename}")
    return filepath


def extract_zip(zip_path: Path, extract_to: Path) -> None:
    """Extract a zip file"""
    print(f"Extracting {zip_path.name}...")
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(extract_to)
    print(f"Extracted to {extract_to}")


def load_boundaries(shapefile_dir: Path, admin_level: int) -> gpd.GeoDataFrame:
    """Load administrative boundaries shapefile"""
    # Find the shapefile for the specified admin level
    shapefiles = list(shapefile_dir.glob(f"**/*adm{admin_level}.shp"))

    if not shapefiles:
        raise FileNotFoundError(f"No shapefile found for admin level {admin_level}")

    shapefile = shapefiles[0]
    print(f"Loading boundaries from {shapefile.name}...")
    gdf = gpd.read_file(shapefile)

    # Ensure it's in EPSG:4326
    if gdf.crs != "EPSG:4326":
        gdf = gdf.to_crs("EPSG:4326")

    return gdf


def load_population_stats(excel_path: Path) -> pd.DataFrame:
    """Load population statistics from Excel"""
    print(f"Loading population statistics from {excel_path.name}...")
    df = pd.read_excel(excel_path)
    return df


def calculate_density(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Calculate population density (people per sq km)"""
    # Calculate area in square kilometers
    gdf_area = gdf.to_crs("EPSG:3857")  # Use projected CRS for area calculation
    gdf['area_sq_km'] = gdf_area.geometry.area / 1_000_000

    # Calculate density
    if 'T_TL' in gdf.columns:
        gdf['population_density'] = gdf['T_TL'] / gdf['area_sq_km']
    elif 'total_population' in gdf.columns:
        gdf['population_density'] = gdf['total_population'] / gdf['area_sq_km']

    return gdf


def prepare_demographics_data(gdf: gpd.GeoDataFrame, admin_level: int) -> list[dict]:
    """Prepare data for database insertion"""
    records = []

    for idx, row in gdf.iterrows():
        # Convert geometry to WKT
        geom_wkt = row.geometry.wkt

        # Extract population data (field names may vary)
        total_pop = None
        male_pop = None
        female_pop = None

        # Try different possible column names
        for col in ['T_TL', 'total_population', 'T_Total']:
            if col in row and pd.notna(row[col]):
                total_pop = int(row[col])
                break

        for col in ['M_TL', 'male_population', 'M_Total']:
            if col in row and pd.notna(row[col]):
                male_pop = int(row[col])
                break

        for col in ['F_TL', 'female_population', 'F_Total']:
            if col in row and pd.notna(row[col]):
                female_pop = int(row[col])
                break

        record = {
            'admin_level': admin_level,
            'adm0_pcode': row.get('ADM0_PCODE', 'BD'),
            'adm0_name': row.get('ADM0_EN', 'Bangladesh'),
            'adm1_pcode': row.get('ADM1_PCODE'),
            'adm1_name': row.get('ADM1_EN'),
            'adm2_pcode': row.get('ADM2_PCODE'),
            'adm2_name': row.get('ADM2_EN'),
            'adm3_pcode': row.get('ADM3_PCODE'),
            'adm3_name': row.get('ADM3_EN'),
            'total_population': total_pop,
            'male_population': male_pop,
            'female_population': female_pop,
            'population_density': row.get('population_density'),
            'geom': geom_wkt
        }

        records.append(record)

    return records


async def insert_data(records: list[dict]) -> None:
    """Insert records into database"""
    print(f"Inserting {len(records)} records into database...")

    async with async_engine.begin() as conn:
        for record in records:
            stmt = text("""
                INSERT INTO bangladesh_demographics (
                    admin_level, adm0_pcode, adm0_name,
                    adm1_pcode, adm1_name, adm2_pcode, adm2_name,
                    adm3_pcode, adm3_name, total_population,
                    male_population, female_population, population_density,
                    geom
                ) VALUES (
                    :admin_level, :adm0_pcode, :adm0_name,
                    :adm1_pcode, :adm1_name, :adm2_pcode, :adm2_name,
                    :adm3_pcode, :adm3_name, :total_population,
                    :male_population, :female_population, :population_density,
                    ST_GeomFromText(:geom, 4326)
                )
            """)
            await conn.execute(stmt, record)

    print("Data inserted successfully!")


async def main():
    """Main function to download and import data"""
    print("Bangladesh Demographics Data Import")
    print("=" * 50)

    # Create database tables
    print("\nCreating database tables...")
    await create_models()

    # Download data
    print("\nDownloading data from HDX...")
    boundaries_zip = download_file(BOUNDARIES_DOWNLOAD, "bgd_boundaries.zip")
    population_excel = download_file(POPULATION_DOWNLOAD, "bgd_population.xlsx")

    # Extract boundaries
    boundaries_dir = DATA_DIR / "boundaries"
    boundaries_dir.mkdir(exist_ok=True)
    extract_zip(boundaries_zip, boundaries_dir)

    # Process each administrative level
    for admin_level in [1, 2, 3]:  # Divisions, Districts, Upazilas
        print(f"\n{'=' * 50}")
        print(f"Processing Admin Level {admin_level}")
        print('=' * 50)

        try:
            # Load boundaries
            gdf = load_boundaries(boundaries_dir, admin_level)
            print(f"Loaded {len(gdf)} features")

            # Calculate density
            gdf = calculate_density(gdf)

            # Prepare data for insertion
            records = prepare_demographics_data(gdf, admin_level)

            # Insert into database
            await insert_data(records)

        except Exception as e:
            print(f"Error processing admin level {admin_level}: {e}")
            continue

    print("\n" + "=" * 50)
    print("Import completed!")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
