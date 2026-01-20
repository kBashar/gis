import json
from typing import Dict, Tuple
from pyproj import Transformer
from shapely.geometry import Polygon
from geoalchemy2.shape import from_shape
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Plot, PlotDetection


# Coordinate transformer: EPSG:3857 (Web Mercator) -> EPSG:4326 (WGS84)
transformer = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)


def transform_coordinates(coords_3857: list) -> list:
    """
    Transform coordinates from EPSG:3857 to EPSG:4326.

    Args:
        coords_3857: List of [x, y] coordinates in EPSG:3857

    Returns:
        List of [lon, lat] coordinates in EPSG:4326
    """
    transformed = []
    for x, y in coords_3857:
        lon, lat = transformer.transform(x, y)
        transformed.append([lon, lat])
    return transformed


async def load_plot_data_from_file(
    file_path: str,
    db: AsyncSession,
    mode: str = "replace"
) -> Dict[str, int]:
    """
    Load plot data from JSON file into database.

    Args:
        file_path: Path to the JSON file
        db: Async database session
        mode: Loading mode - "replace" (default) clears existing data first

    Returns:
        Dictionary with summary: {"plots_loaded": int, "detections_loaded": int}

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If JSON is invalid or missing required fields
    """
    # Read and parse JSON file
    with open(file_path, 'r') as f:
        data = json.load(f)

    if "plot_data" not in data:
        raise ValueError("JSON file must contain 'plot_data' key")

    plot_data = data["plot_data"]

    # If replace mode, delete existing plots (cascade will delete detections)
    if mode == "replace":
        await db.execute(delete(Plot))
        await db.flush()

    plots_loaded = 0
    detections_loaded = 0

    # Process each plot
    for plot_id, plot_info in plot_data.items():
        metadata = plot_info.get("metadata", {})
        detections = plot_info.get("detections", {})

        # Transform polygon coordinates from EPSG:3857 to EPSG:4326
        coords_3857 = metadata.get("plot_polygon", [])
        if not coords_3857:
            print(f"Warning: Plot {plot_id} has no polygon coordinates, skipping")
            continue

        coords_4326 = transform_coordinates(coords_3857)

        # Create Shapely polygon and convert to PostGIS geometry
        polygon = Polygon(coords_4326)
        geom = from_shape(polygon, srid=4326)

        # Create Plot object
        plot = Plot(
            plot_id=plot_id,
            area=metadata.get("area"),
            count=metadata.get("count"),
            object_area=metadata.get("object_area"),
            filename=metadata.get("filename"),
            mean_height=metadata.get("mean_height"),
            geom=geom
        )

        db.add(plot)
        await db.flush()  # Flush to get the plot.id for foreign key

        plots_loaded += 1

        # Create PlotDetection objects for each category
        for category, detection_data in detections.items():
            detection = PlotDetection(
                plot_id=plot.id,
                category=category,
                count=detection_data.get("count"),
                hectare_equivalent=detection_data.get("hectare_equivalent"),
                mean_confidence=detection_data.get("mean_confidence"),
                mean_object_area=detection_data.get("mean_object_area"),
                sum_object_area=detection_data.get("sum_object_area"),
                mean_height=detection_data.get("mean_height"),
                height_std=detection_data.get("height_std"),
                min_height=detection_data.get("min_height"),
                max_height=detection_data.get("max_height")
            )
            db.add(detection)
            detections_loaded += 1

    # Commit transaction
    await db.commit()

    return {
        "plots_loaded": plots_loaded,
        "detections_loaded": detections_loaded
    }
