import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.api.config import settings


def _get_database_url() -> str:
    match settings.environment:
        case "local" | "ci":
            return settings.localhost_database_url_sqlalchemy
        case "prod":
            return settings.neon_url
        case "dev_docker":
            return settings.database_url_sqlalchemy
        case _:
            raise ValueError(f"Unknown environment: {settings.environment}")

db_url = _get_database_url()
new_one = db_url.replace("postgresql+psycopg2", "postgresql+psycopg")

# Set up the database engine using settings
engine = create_engine(
    new_one,
    pool_size=10,
    pool_timeout=30,
    max_overflow=5,
    pool_pre_ping=True,
    pool_recycle=3600,
)

def get_engine():
  return create_engine(
    new_one,
    pool_size=10,
    pool_timeout=30,
    max_overflow=5,
    pool_pre_ping=True,
    pool_recycle=3600,
    plugins=["geoalchemy2"],
  )

logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)

# Create a session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Dependency function to get a database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
