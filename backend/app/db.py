from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "postgresql://gisuser:gispass@localhost:5432/gisdb"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
