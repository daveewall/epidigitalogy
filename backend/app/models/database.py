"""
Database models for the application
"""
from sqlalchemy import create_engine, Column, String, DateTime, Text, Integer, Boolean, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects.postgresql import UUID, INET
import uuid
from datetime import datetime

Base = declarative_base()

class Host(Base):
    """Host identity model"""
    __tablename__ = "hosts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bitdefender_computer_id = Column(String(24), unique=True, nullable=True)
    defender_hostname = Column(String(255), nullable=True)
    fqdn = Column(String(512), nullable=True)
    ip_address = Column(INET, nullable=True)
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
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    host_id = Column(UUID(as_uuid=True), ForeignKey("hosts.id"), nullable=False)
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
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    unified_host_id = Column(UUID(as_uuid=True), ForeignKey("hosts.id"), nullable=False)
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
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    group_type = Column(String(50), nullable=True)
    parent_group_id = Column(UUID(as_uuid=True), ForeignKey("event_groups.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    host_memberships = relationship("HostGroupMembership", back_populates="group")
    parent_group = relationship("EventGroup", remote_side=[id])

class HostGroupMembership(Base):
    """Host-group membership model"""
    __tablename__ = "host_group_membership"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    host_id = Column(UUID(as_uuid=True), ForeignKey("hosts.id"), nullable=False)
    group_id = Column(UUID(as_uuid=True), ForeignKey("event_groups.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    host = relationship("Host", back_populates="group_memberships")
    group = relationship("EventGroup", back_populates="host_memberships")

class User(Base):
    """User model for authentication"""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="viewer")  # admin, analyst, viewer
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Database setup
def get_db_engine(database_url: str):
    """Create database engine"""
    return create_engine(database_url)

def get_db_session(database_url: str):
    """Create database session"""
    engine = get_db_engine(database_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()
def get_db():
    from ..config import settings
    s = get_db_session(settings.database_url)
    try:
        yield s
    finally:
        s.close()
