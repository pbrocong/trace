from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from traceapp.config import get_settings

Base = declarative_base()
_settings = get_settings()
engine = create_engine(_settings.database_url, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
