"""
Database connection manager.
Supports both SQLite (local) and PostgreSQL (production).
"""

import os
from typing import Optional, Any
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool, StaticPool
from .models import Base
import logging

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Manages database connections and sessions.
    Automatically detects SQLite vs PostgreSQL from DATABASE_URL.
    """

    def __init__(self, database_url: Optional[str] = None):
        """
        Initialize database connection.
        
        Args:
            database_url: Connection string
                SQLite: sqlite:///./database/documents.db
                PostgreSQL: postgresql://user:pass@host:5432/dbname
        """
        if database_url is None:
            # Default to local SQLite
            database_url = os.getenv(
                'DATABASE_URL',
                'sqlite:///./docai_local.db'
            )

        self.database_url = database_url
        self.is_sqlite = database_url.startswith('sqlite')
        self.is_postgres = database_url.startswith('postgresql')

        # Create engine with appropriate settings
        engine_args: dict[str, Any] = {
            'echo': False,  # Set True for SQL query logging
        }

        if self.is_sqlite:
            # SQLite specific settings
            engine_args.update({
                'connect_args': {'check_same_thread': False}
            })
            
            # If it's a memory database, we MUST use StaticPool
            if ':memory:' in database_url:
                engine_args['poolclass'] = StaticPool
            
            # Create database directory if needed
            db_path = database_url.replace('sqlite:///', '')
            os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)
            
        elif self.is_postgres:
            # PostgreSQL specific settings
            engine_args.update({
                'pool_size': 10,
                'max_overflow': 20,
                'pool_pre_ping': True,  # Verify connections before use
                'poolclass': QueuePool,
                'connect_args': {
                    'connect_timeout': 10,
                    'options': '-c timezone=utc'
                }
            })

        # Create engine
        self.engine = create_engine(database_url, **engine_args)

        # Enable SQLite foreign keys (disabled by default)
        if self.is_sqlite:
            @event.listens_for(self.engine, "connect")
            def set_sqlite_pragma(dbapi_conn, connection_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA journal_mode=WAL")  # Better concurrency
                cursor.close()

        # Create all tables
        Base.metadata.create_all(self.engine)

        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

        db_type = "SQLite" if self.is_sqlite else "PostgreSQL"
        logger.info(f"✅ Database connected: {db_type}")
        logger.info(f"   URL: {self._mask_password(database_url)}")

    def _mask_password(self, url: str) -> str:
        """Mask password in connection string for logging"""
        if '@' in url:
            # Format: postgresql://user:password@host/db
            parts = url.split('@')
            before_at = parts[0]
            if ':' in before_at:
                protocol_user = before_at.rsplit(':', 1)[0]
                return f"{protocol_user}:****@{parts[1]}"
        return url

    def get_session(self):
        """
        Get a new database session.
        
        Returns:
            SQLAlchemy Session object
        """
        return self.SessionLocal()

    def close(self):
        """Close all database connections"""
        self.engine.dispose()
        logger.info("Database connections closed")


# Singleton instance
_db_manager = None


def get_db_manager() -> DatabaseManager:
    """Get or create DatabaseManager singleton"""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager


def get_db():
    """
    Dependency function for FastAPI.
    Yields a database session and closes it after use.
    
    Usage in FastAPI:
        @app.get("/api/documents")
        async def list_docs(db = Depends(get_db)):
            docs = db.query(Document).all()
            return docs
    """
    db_manager = get_db_manager()
    db = db_manager.get_session()
    try:
        yield db
    finally:
        db.close()
