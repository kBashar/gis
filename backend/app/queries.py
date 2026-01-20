from sqlalchemy import text, select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from pyproj import Transformer

from app.models import Plot, PlotDetection


def pois_within_radius(db, lon, lat, meters):
    return db.execute(
        text("""
        SELECT id, name
        FROM pois
        WHERE ST_DWithin(
          geom::geography,
          ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
          :meters
        );
        """),
        {"lon": lon, "lat": lat, "meters": meters}
    ).fetchall()


async def get_all_plots(db: AsyncSession, limit: int = 100, offset: int = 0):
    """
    Get all plots with pagination, including their detections.

    Args:
        db: Async database session
        limit: Maximum number of plots to return
        offset: Number of plots to skip

    Returns:
        List of Plot objects with detections eager-loaded
    """
    stmt = (
        select(Plot)
        .options(selectinload(Plot.detections))
        .limit(limit)
        .offset(offset)
        .order_by(Plot.id)
    )
    result = await db.execute(stmt)
    return result.scalars().all()


async def get_plot_with_detections(db: AsyncSession, plot_id: str):
    """
    Get a single plot by plot_id with its detections.

    Args:
        db: Async database session
        plot_id: The plot identifier (e.g., "0", "1", etc.)

    Returns:
        Plot object with detections, or None if not found
    """
    stmt = (
        select(Plot)
        .options(selectinload(Plot.detections))
        .where(Plot.plot_id == plot_id)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_plots_in_bbox(
    db: AsyncSession,
    min_lon: float,
    min_lat: float,
    max_lon: float,
    max_lat: float
):
    """
    Get plots within a bounding box using spatial query.

    Args:
        db: Async database session
        min_lon: Minimum longitude (west)
        min_lat: Minimum latitude (south)
        max_lon: Maximum longitude (east)
        max_lat: Maximum latitude (north)

    Returns:
        List of Plot objects within the bounding box
    """
    result = await db.execute(
        text("""
        SELECT id, plot_id, area, count, object_area, filename, mean_height,
               ST_AsText(geom) as geom_wkt
        FROM plots
        WHERE ST_Intersects(
          geom,
          ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326)
        );
        """),
        {
            "min_lon": min_lon,
            "min_lat": min_lat,
            "max_lon": max_lon,
            "max_lat": max_lat
        }
    )
    return result.fetchall()


async def get_detection_stats_by_category(db: AsyncSession, category: str):
    """
    Get aggregated detection statistics for a specific category.

    Args:
        db: Async database session
        category: Detection category (e.g., "Tall", "Gran")

    Returns:
        Dictionary with aggregated statistics
    """
    stmt = (
        select(
            func.count(PlotDetection.id).label("num_plots"),
            func.sum(PlotDetection.count).label("total_count"),
            func.avg(PlotDetection.mean_confidence).label("avg_confidence"),
            func.sum(PlotDetection.sum_object_area).label("total_object_area"),
            func.avg(PlotDetection.mean_height).label("avg_height"),
        )
        .where(PlotDetection.category == category)
    )

    result = await db.execute(stmt)
    row = result.one()

    return {
        "category": category,
        "num_plots": row.num_plots or 0,
        "total_count": float(row.total_count) if row.total_count else 0.0,
        "avg_confidence": float(row.avg_confidence) if row.avg_confidence else 0.0,
        "total_object_area": float(row.total_object_area) if row.total_object_area else 0.0,
        "avg_height": float(row.avg_height) if row.avg_height else 0.0,
    }


async def get_plots_within_polygon(db: AsyncSession, polygon_coords: list, srid: int = 4326):
    """
    Get plots that are completely within a polygon (strict containment).
    Uses ST_Within - plot geometry must be entirely inside the query polygon.

    Args:
        db: Async database session
        polygon_coords: List of [lon, lat] coordinate pairs forming the polygon
                       Example: [[lon1, lat1], [lon2, lat2], [lon3, lat3], [lon1, lat1]]
        srid: Spatial reference system ID (default: 4326 for WGS84)

    Returns:
        List of dictionaries with plot_id and filename
    """
    # Convert coordinates to WKT format
    coords_str = ", ".join([f"{lon} {lat}" for lon, lat in polygon_coords])
    wkt_polygon = f"POLYGON(({coords_str}))"

    result = await db.execute(
        text("""
        SELECT plot_id, filename
        FROM plots
        WHERE ST_Within(geom, ST_GeomFromText(:polygon, :srid))
        ORDER BY plot_id;
        """),
        {"polygon": wkt_polygon, "srid": srid}
    )

    return [{"plot_id": row.plot_id, "filename": row.filename} for row in result.fetchall()]


async def get_plots_intersecting_polygon(db: AsyncSession, polygon_coords: list, srid: int = 4326):
    """
    Get plots that intersect with a polygon (includes partial overlaps).
    Uses ST_Intersects - any overlap between plot and query polygon counts.

    Args:
        db: Async database session
        polygon_coords: List of [lon, lat] coordinate pairs forming the polygon
                       Example: [[lon1, lat1], [lon2, lat2], [lon3, lat3], [lon1, lat1]]
        srid: Spatial reference system ID (default: 4326 for WGS84)

    Returns:
        List of dictionaries with plot_id and filename
    """
    # Convert coordinates to WKT format
    coords_str = ", ".join([f"{lon} {lat}" for lon, lat in polygon_coords])
    wkt_polygon = f"POLYGON(({coords_str}))"

    result = await db.execute(
        text("""
        SELECT plot_id, filename
        FROM plots
        WHERE ST_Intersects(geom, ST_GeomFromText(:polygon, :srid))
        ORDER BY plot_id;
        """),
        {"polygon": wkt_polygon, "srid": srid}
    )

    return [{"plot_id": row.plot_id, "filename": row.filename} for row in result.fetchall()]


async def get_plots_within_polygon_any_srid(
    db: AsyncSession,
    polygon_coords: list,
    source_srid: int = 3857
):
    """
    Get plots completely within a polygon, with automatic coordinate transformation.
    Transforms input coordinates from source_srid to EPSG:4326 for querying.

    Args:
        db: Async database session
        polygon_coords: List of [x, y] coordinate pairs in source_srid
                       Example: [[x1, y1], [x2, y2], [x3, y3], [x1, y1]]
        source_srid: Source coordinate system (default: 3857 for Web Mercator)

    Returns:
        List of dictionaries with plot_id and filename
    """
    # Transform coordinates if not already in EPSG:4326
    if source_srid != 4326:
        transformer = Transformer.from_crs(f"EPSG:{source_srid}", "EPSG:4326", always_xy=True)
        transformed_coords = [transformer.transform(x, y) for x, y in polygon_coords]
    else:
        transformed_coords = polygon_coords

    # Use the existing function with transformed coordinates
    return await get_plots_within_polygon(db, transformed_coords, srid=4326)


async def get_plots_intersecting_polygon_any_srid(
    db: AsyncSession,
    polygon_coords: list,
    source_srid: int = 3857
):
    """
    Get plots intersecting a polygon, with automatic coordinate transformation.
    Transforms input coordinates from source_srid to EPSG:4326 for querying.

    Args:
        db: Async database session
        polygon_coords: List of [x, y] coordinate pairs in source_srid
                       Example: [[x1, y1], [x2, y2], [x3, y3], [x1, y1]]
        source_srid: Source coordinate system (default: 3857 for Web Mercator)

    Returns:
        List of dictionaries with plot_id and filename
    """
    # Transform coordinates if not already in EPSG:4326
    if source_srid != 4326:
        transformer = Transformer.from_crs(f"EPSG:{source_srid}", "EPSG:4326", always_xy=True)
        transformed_coords = [transformer.transform(x, y) for x, y in polygon_coords]
    else:
        transformed_coords = polygon_coords

    # Use the existing function with transformed coordinates
    return await get_plots_intersecting_polygon(db, transformed_coords, srid=4326)
