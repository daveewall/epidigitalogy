"""
Database service for managing database operations
"""
import ipaddress
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, asc
from ..models.database import Host, Event, HostMapping, EventGroup, HostGroupMembership, User
from ..config import settings
from ..plugins.manager import plugin_manager

class DatabaseService:
    """Service for database operations"""
    
    def __init__(self, database_url: str = None):
        self.database_url = database_url or settings.database_url
    
    def get_session(self) -> Session:
        """Get database session"""
        from ..models.database import get_db_session
        return get_db_session()
    
    def save_events(self, events: List[Any]) -> int:
        """Save unified events to database"""
        session = self.get_session()
        try:
            # Convert unified events to database models
            db_events = []
            for event in events:
                # First, ensure host exists
                host = self._get_or_create_host(session, event.host_id, event.source_system, event.raw_payload)
                
                # Create event
                db_event = Event(
                    host_id=host.id,
                    timestamp=event.timestamp,
                    source_system=event.source_system,
                    source_event_id=event.source_event_id,
                    event_type=event.event_type,
                    severity=event.severity,
                    threat_name=event.threat_name,
                    threat_id=event.threat_id,
                    category=event.category,
                    action_taken=event.action_taken,
                    file_path=event.file_path,
                    file_hash_md5=event.file_hash_md5,
                    file_hash_sha256=event.file_hash_sha256,
                    process_context=event.process_context,
                    user_context=event.user_context,
                    network_context=event.network_context,
                    raw_payload=event.raw_payload
                )
                db_events.append(db_event)
            
            # Bulk insert
            session.bulk_save_objects(db_events)
            session.commit()
            
            return len(db_events)
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def _get_or_create_host(self, session: Session, host_id: str, source_system: str, raw_payload: Dict[str, Any]) -> Host:
        """Get or create host record"""
        # Try to find existing host
        host = session.query(Host).filter(Host.id == host_id).first()
        
        if not host:
            # Create new host
            host = Host(id=host_id)
            session.add(host)
            session.flush()  # Get the ID
        
        # Update host information
        self._update_host_from_event(session, host, source_system, raw_payload)
        
        return host
    
    def _update_host_from_event(
        self, session: Session, host: Host, source_system: str, raw_payload: Dict[str, Any]
    ):
        """Fill in host details that are still missing from the event payload"""
        identity = plugin_manager.extract_host_identity(source_system, raw_payload) or {}

        # The only hostname column; the UI shows it for hosts from every source
        if not host.defender_hostname and identity.get("hostname"):
            host.defender_hostname = identity["hostname"]
        if not host.fqdn and identity.get("fqdn"):
            host.fqdn = identity["fqdn"]
        if not host.ip_address and identity.get("ip_address"):
            try:
                host.ip_address = str(ipaddress.ip_address(identity["ip_address"]))
            except ValueError:
                pass  # not a single address; don't fail the whole batch over it

        computer_id = identity.get("computer_id")
        if not host.bitdefender_computer_id and computer_id and len(computer_id) <= 24:
            # The column is unique; a renamed computer keeps its ID on the old host
            taken = session.query(Host.id).filter(
                Host.bitdefender_computer_id == computer_id
            ).first()
            if not taken:
                host.bitdefender_computer_id = computer_id

        session.flush()
    
    def get_events_with_filters(
        self,
        skip: int = 0,
        limit: int = 100,
        host_id: Optional[str] = None,
        source_system: Optional[str] = None,
        event_type: Optional[str] = None,
        severity: Optional[str] = None,
        start_date: Optional[Any] = None,
        end_date: Optional[Any] = None
    ) -> List[Event]:
        """Get events with filtering"""
        session = self.get_session()
        try:
            query = session.query(Event)
            
            # Apply filters
            if host_id:
                query = query.filter(Event.host_id == host_id)
            if source_system:
                query = query.filter(Event.source_system == source_system)
            if event_type:
                query = query.filter(Event.event_type == event_type)
            if severity:
                query = query.filter(Event.severity == severity)
            if start_date:
                query = query.filter(Event.timestamp >= start_date)
            if end_date:
                query = query.filter(Event.timestamp <= end_date)
            
            # Order by timestamp descending
            query = query.order_by(desc(Event.timestamp))
            
            # Apply pagination
            events = query.offset(skip).limit(limit).all()
            
            return events
            
        finally:
            session.close()
    
    def get_hosts_with_filters(
        self,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None
    ) -> List[Host]:
        """Get hosts with filtering"""
        session = self.get_session()
        try:
            query = session.query(Host)
            
            # Apply search filter
            if search:
                search_term = f"%{search}%"
                query = query.filter(
                    Host.defender_hostname.ilike(search_term) |
                    Host.bitdefender_computer_id.ilike(search_term) |
                    Host.fqdn.ilike(search_term)
                )
            
            # Order by last_seen descending
            query = query.order_by(desc(Host.last_seen))
            
            # Apply pagination
            hosts = query.offset(skip).limit(limit).all()
            
            return hosts
            
        finally:
            session.close()