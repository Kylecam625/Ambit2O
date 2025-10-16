"""Database initialization and session management."""

import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.pool import StaticPool
from backend.models import Base
from backend.config import config

logger = logging.getLogger(__name__)


class Database:
    """Database manager for Ambit 2.0."""
    
    def __init__(self):
        """Initialize database connection."""
        self.engine = None
        self.Session = None
        self._setup_database()
    
    def _setup_database(self):
        """Set up database engine and session."""
        try:
            # Create engine with connection pooling
            self.engine = create_engine(
                config.SQLALCHEMY_DATABASE_URI,
                echo=config.FLASK_DEBUG,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool
            )
            
            # Create session factory
            session_factory = sessionmaker(bind=self.engine)
            self.Session = scoped_session(session_factory)
            
            # Create all tables
            Base.metadata.create_all(self.engine)
            
            logger.info(f"Database initialized at {config.DATABASE_PATH}")
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    def get_session(self):
        """Get a new database session."""
        return self.Session()
    
    def close_session(self):
        """Close current session."""
        self.Session.remove()
    
    def reset_database(self):
        """Drop and recreate all tables. Use with caution!"""
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)
        logger.warning("Database has been reset!")


# Global database instance
db = Database()


def get_db_session():
    """Get database session for dependency injection."""
    session = db.get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

