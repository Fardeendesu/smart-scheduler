# utils/db.py
# ----------------------------------
"""
Database utility for the project.
Provides SQLAlchemy engine, sessionmaker, context manager,
and helper functions for DB initialization and heavy workloads.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from contextlib import contextmanager
from logging import getLogger

logger = getLogger("project_logger")

# -----------------------------
# Database Configuration
# -----------------------------
DB_URL = os.getenv("DATABASE_URL", "sqlite:///./project.db")  # default SQLite for dev

# SQLAlchemy engine with connection pooling (adjust pool_size for heavy workloads)
engine = create_engine(
    DB_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DB_URL else {},
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=False,  # Set True for debugging SQL queries
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

# -----------------------------
# Context manager for sessions
# -----------------------------
@contextmanager
def get_db() -> Session:
    """
    Provide a transactional scope around a series of operations.
    Example:
        with get_db() as db:
            db.query(Section).all()
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Database transaction failed: {e}")
        raise
    finally:
        db.close()

# -----------------------------
# Helper functions
# -----------------------------
def init_db():
    """
    Initialize the database by creating all tables.
    """
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

def drop_db():
    """
    Drop all tables from the database.
    Useful for testing or resetting the database.
    """
    try:
        Base.metadata.drop_all(bind=engine)
        logger.warning("All database tables dropped.")
    except Exception as e:
        logger.error(f"Failed to drop database: {e}")
        raise

# -----------------------------
# Optional: Dependency for FastAPI
# -----------------------------
def get_db_dependency():
    """
    FastAPI dependency to use in routes.
    Example:
        @app.get("/sections/")
        def read_sections(db: Session = Depends(get_db_dependency())):
            return db.query(Section).all()
    """
    from fastapi import Depends
    return Depends(get_db)
