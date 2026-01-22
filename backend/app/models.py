from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Index, func
from geoalchemy2 import Geometry
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class POI(Base):
    __tablename__ = "pois"

    id = Column(Integer, primary_key=True)
    name = Column(String)
    geom = Column(Geometry("POINT", srid=4326))


class Plot(Base):
    __tablename__ = "plots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    plot_id = Column(String, unique=True, nullable=False, index=True)
    area = Column(Float)
    count = Column(Float)
    object_area = Column(Float)
    filename = Column(String)
    mean_height = Column(Float)
    geom = Column(Geometry("POLYGON", srid=3857))  # EPSG:3857 Web Mercator
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relationship to detections
    detections = relationship("PlotDetection", back_populates="plot", cascade="all, delete-orphan")


class PlotDetection(Base):
    __tablename__ = "plot_detections"

    id = Column(Integer, primary_key=True, autoincrement=True)
    plot_id = Column(Integer, ForeignKey("plots.id", ondelete="CASCADE"), nullable=False)
    category = Column(String, nullable=False)
    count = Column(Float)
    hectare_equivalent = Column(Float)
    mean_confidence = Column(Float)
    mean_object_area = Column(Float)
    sum_object_area = Column(Float)
    mean_height = Column(Float)
    height_std = Column(Float)
    min_height = Column(Float)
    max_height = Column(Float)

    # Relationship to plot
    plot = relationship("Plot", back_populates="detections")

    # Index for efficient category queries
    __table_args__ = (
        Index('idx_plot_detection_category', 'category'),
        Index('idx_plot_detection_plot_id', 'plot_id'),
    )
