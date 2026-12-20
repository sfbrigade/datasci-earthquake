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

mymy = _get_database_url()
print(f'mymy = {mymy[:70]}')
h = mymy.startswith("postgresql+psycopg2")
print(f'before startswith = {h}')
nn = mymy.replace("postgresql+psycopg2", "postgresql+psycopg")
h = nn.startswith("postgresql+psycopg2")
print(f'after startswith = {h}')

# Set up the database engine using settings
engine = create_engine(
#    nn,
    _get_database_url(),
    pool_size=10,
    pool_timeout=30,
    max_overflow=5,
    pool_pre_ping=True,
    pool_recycle=3600,
)

def get_engine():
  return create_engine(
    nn,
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
