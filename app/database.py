
from sqlalchemy import create_engine
from sqlalchemy.orm import (
    sessionmaker,
    Session,
    DeclarativeBase
)
from pydantic_settings import BaseSettings, SettingsConfigDict


# Read environment configuration
class Settings(BaseSettings):
    DATABASE_URL: str
    APP_ENV: str = "development"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()


# Create database engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True
)


# Create SQLAlchemy Base
class Base(DeclarativeBase):
    pass


# Create database session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


# Database session dependency
def get_db():
    db: Session = SessionLocal()

    try:
        yield db
    finally:
        db.close()
