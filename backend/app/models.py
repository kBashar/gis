from sqlalchemy import Column, Integer, String, Float, BigInteger
from geoalchemy2 import Geometry
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class POI(Base):
    __tablename__ = "pois"

    id = Column(Integer, primary_key=True)
    name = Column(String)
    geom = Column(Geometry("POINT", srid=4326))


class BangladeshDemographics(Base):
    __tablename__ = "bangladesh_demographics"

    id = Column(Integer, primary_key=True)

    # Administrative codes and names
    admin_level = Column(Integer)  # 0=country, 1=division, 2=district, 3=upazila
    adm0_pcode = Column(String)
    adm0_name = Column(String)
    adm1_pcode = Column(String)
    adm1_name = Column(String)
    adm2_pcode = Column(String)
    adm2_name = Column(String)
    adm3_pcode = Column(String)
    adm3_name = Column(String)

    # Population statistics
    total_population = Column(BigInteger)
    male_population = Column(BigInteger)
    female_population = Column(BigInteger)
    population_density = Column(Float)  # people per sq km

    # Geometry
    geom = Column(Geometry("MULTIPOLYGON", srid=4326))
