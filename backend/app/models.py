from sqlalchemy import Column, Integer, String
from geoalchemy2 import Geometry
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class POI(Base):
    __tablename__ = "pois"

    id = Column(Integer, primary_key=True)
    name = Column(String)
    geom = Column(Geometry("POINT", srid=4326))
