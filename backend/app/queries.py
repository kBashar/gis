from sqlalchemy import text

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
