from fastapi import FastAPI, Depends, HTTPException
from contextlib import asynccontextmanager
from pydantic import BaseModel

from app.db import SessionLocal, create_models
from app.queries import (
    pois_within_radius,
    get_all_plots,
    get_plot_with_detections,
    get_detection_stats_by_category,
    get_plots_within_polygon,
    get_plots_intersecting_polygon,
    get_plots_within_polygon_any_srid,
    get_plots_intersecting_polygon_any_srid
)
from app.loaders import load_plot_data_from_file


class GeoJSONPolygon(BaseModel):
    """Standard GeoJSON Polygon."""
    type: str = "Polygon"
    coordinates: list[list[list[float]]]  # [[[x1, y1], [x2, y2], ...]]


class PolygonQueryRequest(BaseModel):
    """Polygon query with GeoJSON geometry and optional SRID."""
    geometry: GeoJSONPolygon
    srid: int = 4326  # Default to EPSG:4326 (WGS84) per GeoJSON standard

async def initialize_database():
    await create_models()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await initialize_database()
    yield

app = FastAPI(lifespan=lifespan)


async def get_db():
    """Dependency to get async database session."""
    async with SessionLocal() as session:
        yield session


@app.get("/nearby")
def nearby(lon: float, lat: float, meters: int = 500):
    db = SessionLocal()
    rows = pois_within_radius(db, lon, lat, meters)
    return [{"id": r.id, "name": r.name} for r in rows]


@app.get("/")
def root():
    return "hello world"


@app.post("/admin/load-plots")
async def load_plots(
    file_path: str = "digital_sampling_plot_default.json",
    db = Depends(get_db)
):
    """
    Load plot data from JSON file into database.
    Development/admin endpoint for convenient data loading.
    """
    try:
        result = await load_plot_data_from_file(file_path, db, mode="replace")
        return {
            "status": "success",
            "message": "Plot data loaded successfully",
            "plots_loaded": result["plots_loaded"],
            "detections_loaded": result["detections_loaded"]
        }
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading data: {str(e)}")


@app.get("/plots")
async def list_plots(
    limit: int = 100,
    offset: int = 0,
    db = Depends(get_db)
):
    """
    Get all plots with their detections.
    Supports pagination via limit and offset parameters.
    """
    plots = await get_all_plots(db, limit=limit, offset=offset)

    return {
        "count": len(plots),
        "plots": [
            {
                "id": plot.id,
                "plot_id": plot.plot_id,
                "area": plot.area,
                "count": plot.count,
                "object_area": plot.object_area,
                "filename": plot.filename,
                "mean_height": plot.mean_height,
                "detections": [
                    {
                        "category": det.category,
                        "count": det.count,
                        "hectare_equivalent": det.hectare_equivalent,
                        "mean_confidence": det.mean_confidence,
                        "mean_object_area": det.mean_object_area,
                        "sum_object_area": det.sum_object_area,
                        "mean_height": det.mean_height,
                        "height_std": det.height_std,
                        "min_height": det.min_height,
                        "max_height": det.max_height,
                    }
                    for det in plot.detections
                ]
            }
            for plot in plots
        ]
    }


@app.get("/plots/{plot_id}")
async def get_plot(plot_id: str, db = Depends(get_db)):
    """
    Get a specific plot by its plot_id with all detections.
    """
    plot = await get_plot_with_detections(db, plot_id)

    if not plot:
        raise HTTPException(status_code=404, detail=f"Plot not found: {plot_id}")

    return {
        "id": plot.id,
        "plot_id": plot.plot_id,
        "area": plot.area,
        "count": plot.count,
        "object_area": plot.object_area,
        "filename": plot.filename,
        "mean_height": plot.mean_height,
        "detections": [
            {
                "category": det.category,
                "count": det.count,
                "hectare_equivalent": det.hectare_equivalent,
                "mean_confidence": det.mean_confidence,
                "mean_object_area": det.mean_object_area,
                "sum_object_area": det.sum_object_area,
                "mean_height": det.mean_height,
                "height_std": det.height_std,
                "min_height": det.min_height,
                "max_height": det.max_height,
            }
            for det in plot.detections
        ]
    }


@app.get("/detections/stats/{category}")
async def detection_stats(category: str, db = Depends(get_db)):
    """
    Get aggregated statistics for a detection category (e.g., 'Tall' or 'Gran').
    """
    stats = await get_detection_stats_by_category(db, category)
    return stats


@app.post("/plots/query/within")
async def query_plots_within(request: PolygonQueryRequest, db = Depends(get_db)):
    """
    Find plots that are completely contained within the given polygon.
    Uses strict spatial containment (ST_Within).

    Request body (Standard GeoJSON with optional SRID):
    {
        "geometry": {
            "type": "Polygon",
            "coordinates": [
                [
                    [x1, y1],
                    [x2, y2],
                    [x3, y3],
                    [x1, y1]
                ]
            ]
        },
        "srid": 3857
    }

    Examples:

    EPSG:3857 (Web Mercator):
    {
        "geometry": {
            "type": "Polygon",
            "coordinates": [[
                [1853669.178, 8910687.251],
                [1853806.425, 8910698.174],
                [1853883.834, 8910595.120],
                [1853715.718, 8910556.653],
                [1853637.360, 8910631.213],
                [1853669.178, 8910687.251]
            ]]
        },
        "srid": 3857
    }

    EPSG:4326 (WGS84, default):
    {
        "geometry": {
            "type": "Polygon",
            "coordinates": [[
                [16.65, 62.21],
                [16.67, 62.21],
                [16.67, 62.23],
                [16.65, 62.23],
                [16.65, 62.21]
            ]]
        }
    }

    Returns:
        List of plots with plot_id and filename
    """
    try:
        # Extract exterior ring coordinates
        if not request.geometry.coordinates or not request.geometry.coordinates[0]:
            raise HTTPException(status_code=400, detail="Invalid polygon coordinates")

        coords = request.geometry.coordinates[0]

        # Use appropriate query function based on SRID
        results = await get_plots_within_polygon_any_srid(
            db,
            coords,
            source_srid=request.srid
        )

        return {
            "query_type": "within",
            "srid": request.srid,
            "count": len(results),
            "plots": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query error: {str(e)}")


@app.post("/plots/query/intersects")
async def query_plots_intersecting(request: PolygonQueryRequest, db = Depends(get_db)):
    """
    Find plots that intersect with the given polygon (includes partial overlaps).
    Uses spatial intersection (ST_Intersects).

    Request body (Standard GeoJSON with optional SRID):
    {
        "geometry": {
            "type": "Polygon",
            "coordinates": [
                [
                    [x1, y1],
                    [x2, y2],
                    [x3, y3],
                    [x1, y1]
                ]
            ]
        },
        "srid": 3857
    }

    Examples:

    EPSG:3857 (Web Mercator):
    {
        "geometry": {
            "type": "Polygon",
            "coordinates": [[
                [1853669.178, 8910687.251],
                [1853806.425, 8910698.174],
                [1853883.834, 8910595.120],
                [1853715.718, 8910556.653],
                [1853637.360, 8910631.213],
                [1853669.178, 8910687.251]
            ]]
        },
        "srid": 3857
    }

    EPSG:4326 (WGS84, default):
    {
        "geometry": {
            "type": "Polygon",
            "coordinates": [[
                [16.65, 62.21],
                [16.67, 62.21],
                [16.67, 62.23],
                [16.65, 62.23],
                [16.65, 62.21]
            ]]
        }
    }

    Returns:
        List of plots with plot_id and filename
    """
    try:
        # Extract exterior ring coordinates
        if not request.geometry.coordinates or not request.geometry.coordinates[0]:
            raise HTTPException(status_code=400, detail="Invalid polygon coordinates")

        coords = request.geometry.coordinates[0]

        # Use appropriate query function based on SRID
        results = await get_plots_intersecting_polygon_any_srid(
            db,
            coords,
            source_srid=request.srid
        )

        return {
            "query_type": "intersects",
            "srid": request.srid,
            "count": len(results),
            "plots": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query error: {str(e)}")