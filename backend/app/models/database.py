"""
Database models for the application
"""
from sqlalchemy import create_engine, Column, String, DateTime, Text, Integer, Boolean, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
from sqlalchemy.dialects.postgresql import UUID, INET
from sqlalchemy import event
from typing import Optional
import uuid
from datetime import datetime

Base = declarative_base()

# Dialect-aware column types: resolved at class-definition time from the
# configured database URL. PostgreSQL uses native UUID/INET; SQLite falls
# back to String. The URL is read from settings at import time so the
# binding happens before any model class is defined.
from ..config import settings as _settings

def _resolve_database_url() -> str:
    """Resolve the database URL, falling back to SQLite if PostgreSQL is unavailable."""
    url = _settings.database_url
    if url.startswith("postgresql"):
        try:
            from sqlalchemy import create_engine, text
            engine = create_engine(url)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            engine.dispose()
            return url
        except Exception:
            return "sqlite:///./epidigitalogy.db"
    return url

_DATABASE_URL: str = _resolve_database_url()

class _DialectType:
    """Resolves a column type based on the configured database URL."""
    def __init__(self, pg_type, sqlite_type):
        self._pg_type = pg_type
        self._sqlite_type = sqlite_type

    def __call__(self):
        if _DATABASE_URL.startswith("sqlite"):
            return self._sqlite_type()
        return self._pg_type()

UUID_TYPE = _DialectType(UUID, String)
INET_TYPE = _DialectType(INET, String)

# For SQLite, we need to convert UUID objects to strings before binding
_USE_SQLITE = _DATABASE_URL.startswith("sqlite")

@event.listens_for(Session, "before_flush")
def _before_flush(session, flush_context, instances):
    """Convert UUID objects to strings for SQLite before flush"""
    if not _USE_SQLITE:
        return
    for obj in session.new:
        for attr in obj.__table__.columns:
            value = getattr(obj, attr.key, None)
            if isinstance(value, uuid.UUID):
                setattr(obj, attr.key, str(value))

class Host(Base):
    """Host identity model"""
    __tablename__ = "hosts"

    id = Column(UUID_TYPE(), primary_key=True, default=lambda: str(uuid.uuid4()))
    bitdefender_computer_id = Column(String(24), unique=True, nullable=True)
    defender_hostname = Column(String(255), nullable=True)
    fqdn = Column(String(512), nullable=True)
    ip_address = Column(INET_TYPE(), nullable=True)
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    os_info = Column(JSON, nullable=True)
    agent_status = Column(String(50), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    events = relationship("Event", back_populates="host")
    group_memberships = relationship("HostGroupMembership", back_populates="host")

class Event(Base):
    """Unified event model"""
    __tablename__ = "events"
    
    id = Column(UUID_TYPE(), primary_key=True, default=lambda: str(uuid.uuid4()))
    host_id = Column(UUID_TYPE(), ForeignKey("hosts.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    source_system = Column(String(50), nullable=False)
    source_event_id = Column(String(255), nullable=True)
    event_type = Column(String(100), nullable=False)
    severity = Column(String(20), nullable=True)
    threat_name = Column(String(500), nullable=True)
    threat_id = Column(String(100), nullable=True)
    category = Column(String(100), nullable=True)
    action_taken = Column(String(100), nullable=True)
    file_path = Column(Text, nullable=True)
    file_hash_md5 = Column(String(32), nullable=True)
    file_hash_sha256 = Column(String(64), nullable=True)
    process_context = Column(JSON, nullable=True)
    user_context = Column(JSON, nullable=True)
    network_context = Column(JSON, nullable=True)
    raw_payload = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    host = relationship("Host", back_populates="events")

class HostMapping(Base):
    """Host mapping model for cross-system correlation"""
    __tablename__ = "host_mapping"
    
    id = Column(UUID_TYPE(), primary_key=True, default=lambda: str(uuid.uuid4()))
    unified_host_id = Column(UUID_TYPE(), ForeignKey("hosts.id"), nullable=False)
    bitdefender_computer_id = Column(String(24), nullable=True)
    defender_hostname = Column(String(255), nullable=True)
    defender_host_id = Column(String(255), nullable=True)
    mapping_type = Column(String(50), nullable=False, default="automatic")
    confidence = Column(String(20), default="medium")
    first_mapped = Column(DateTime, default=datetime.utcnow)
    last_verified = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text, nullable=True)

class EventGroup(Base):
    """Event group model for reporting"""
    __tablename__ = "event_groups"
    
    id = Column(UUID_TYPE(), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    group_type = Column(String(50), nullable=True)
    parent_group_id = Column(UUID_TYPE(), ForeignKey("event_groups.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    host_memberships = relationship("HostGroupMembership", back_populates="group")
    parent_group = relationship("EventGroup", remote_side=[id])

class HostGroupMembership(Base):
    """Host-group membership model"""
    __tablename__ = "host_group_membership"
    
    id = Column(UUID_TYPE(), primary_key=True, default=lambda: str(uuid.uuid4()))
    host_id = Column(UUID_TYPE(), ForeignKey("hosts.id"), nullable=False)
    group_id = Column(UUID_TYPE(), ForeignKey("event_groups.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    host = relationship("Host", back_populates="group_memberships")
    group = relationship("EventGroup", back_populates="host_memberships")

class User(Base):
    """User model for authentication"""
    __tablename__ = "users"
    
    id = Column(UUID_TYPE(), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="viewer")  # admin, analyst, viewer
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Database setup
_database_url_override: Optional[str] = None
_engine = None
_SessionLocal = None


def set_database_url(database_url: str):
    """Set the database URL (call at startup before using DI)"""
    global _database_url_override, _engine, _SessionLocal, _DATABASE_URL
    _database_url_override = database_url
    _DATABASE_URL = database_url  # keep dialect-aware column types in sync
    _engine = None  # force re-creation on next get_db_engine call
    _SessionLocal = None


def get_db_engine(database_url: Optional[str] = None):
    """Create database engine"""
    global _engine
    if _engine is None:
        url = database_url or _database_url_override or _DATABASE_URL
        if not url:
            raise RuntimeError("Database URL not configured. Call set_database_url() at startup.")
        _engine = create_engine(url)
    return _engine


def get_db_session():
    """Create database session (FastAPI dependency)"""
    global _SessionLocal
    if _SessionLocal is None:
        engine = get_db_engine()
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return _SessionLocal()