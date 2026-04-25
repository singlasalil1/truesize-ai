"""
Database configuration and session management.
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# SQLite database URL (easy to switch to PostgreSQL later)
DATABASE_URL = "sqlite:///./truesize.db"

# For PostgreSQL (future):
# DATABASE_URL = "postgresql://user:password@localhost/truesize"

# Create engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


def get_db():
    """
    Dependency function to get database session.
    Use with FastAPI's Depends.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Initialize database - create all tables.
    Call this on startup.
    """
    from app.models import Feedback, SizeChart  # Import models to register them
    Base.metadata.create_all(bind=engine)
    print("✓ Database initialized successfully")
