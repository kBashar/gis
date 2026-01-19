# Bangladesh Demographics Data Import

This guide explains how to download and import Bangladesh population and density data into your PostGIS database.

## Data Source

Data is sourced from the **Humanitarian Data Exchange (HDX)**:
- Administrative Boundaries (Divisions, Districts, Upazilas)
- Population Statistics (2022)
- Coverage: Admin levels 1-3

## Prerequisites

1. PostgreSQL with PostGIS extension running
2. Python dependencies installed

## Setup

### 1. Install Dependencies

```bash
cd backend
pip install -e .
```

This will install all required packages including:
- geopandas (for spatial data processing)
- pandas (for data manipulation)
- requests (for downloading files)
- openpyxl (for Excel file reading)

### 2. Start Database

Make sure your PostGIS database is running:

```bash
docker-compose up -d db
```

## Import Data

Run the import script:

```bash
cd backend
python -m app.import_bangladesh_data
```

The script will:
1. Download administrative boundaries shapefile from HDX
2. Download population statistics from HDX
3. Process data for admin levels 1 (Divisions), 2 (Districts), and 3 (Upazilas)
4. Calculate population density
5. Insert data into the `bangladesh_demographics` table

## Data Structure

The `bangladesh_demographics` table contains:

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| admin_level | Integer | 1=Division, 2=District, 3=Upazila |
| adm0_pcode | String | Country code (BD) |
| adm0_name | String | Country name (Bangladesh) |
| adm1_pcode | String | Division code |
| adm1_name | String | Division name |
| adm2_pcode | String | District code |
| adm2_name | String | District name |
| adm3_pcode | String | Upazila code |
| adm3_name | String | Upazila name |
| total_population | BigInteger | Total population |
| male_population | BigInteger | Male population |
| female_population | BigInteger | Female population |
| population_density | Float | People per sq km |
| geom | MultiPolygon | Boundary geometry (EPSG:4326) |

## Example Queries

### Get all divisions with population
```sql
SELECT adm1_name, total_population, population_density
FROM bangladesh_demographics
WHERE admin_level = 1
ORDER BY total_population DESC;
```

### Get districts in a specific division
```sql
SELECT adm2_name, total_population, population_density
FROM bangladesh_demographics
WHERE admin_level = 2 AND adm1_name = 'Dhaka'
ORDER BY total_population DESC;
```

### Find most densely populated upazilas
```sql
SELECT adm3_name, adm2_name, population_density, total_population
FROM bangladesh_demographics
WHERE admin_level = 3
ORDER BY population_density DESC
LIMIT 10;
```

### Get boundaries as GeoJSON
```sql
SELECT jsonb_build_object(
    'type', 'Feature',
    'properties', jsonb_build_object(
        'name', adm2_name,
        'population', total_population,
        'density', population_density
    ),
    'geometry', ST_AsGeoJSON(geom)::jsonb
) as feature
FROM bangladesh_demographics
WHERE admin_level = 2;
```

## Notes

- Data vintage: 2022 (most recent available from HDX)
- Coordinate system: EPSG:4326 (WGS84)
- Administrative levels: 1 (8 divisions), 2 (64 districts), 3 (544 upazilas)
- The import script is idempotent - run it multiple times safely

## Troubleshooting

### Database connection error
Ensure your database is running and connection settings in `app/db.py` are correct.

### Download fails
The HDX URLs may change. Check the datasets at:
- https://data.humdata.org/dataset/cod-ab-bgd
- https://data.humdata.org/dataset/cod-ps-bgd

### Missing dependencies
Run `pip install -e .` in the backend directory to install all dependencies.
