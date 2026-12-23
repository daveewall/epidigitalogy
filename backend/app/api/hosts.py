"""
Hosts API endpoints with database integration
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from uuid import UUID
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, or_
from ..models.database import Host, Event, HostGroupMembership, get_db_session

router = APIRouter()

class HostBase(BaseModel):
    bitdefender_computer_id: Optional[str] = None
    defender_hostname: Optional[str] = None
    fqdn: Optional[str] = None
    ip_address: Optional[str] = None
    os_info: Optional[dict] = None
    agent_status: Optional[str] = None

class HostCreate(HostBase):
    pass

class HostResponse(HostBase):
    id: UUID
    first_seen: datetime
    last_seen: datetime
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

@router.get("/", response_model=List[HostResponse])
async def get_hosts(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    db: Session = Depends(get_db_session)
):
    """Get hosts with pagination and search"""
    try:
        # Build query
        query = db.query(Host)
        
        # Apply search filter
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    Host.defender_hostname.ilike(search_term),
                    Host.bitdefender_computer_id.ilike(search_term),
                    Host.fqdn.ilike(search_term)
                )
            )
        
        # Order by last_seen descending
        query = query.order_by(desc(Host.last_seen))
        
        # Apply pagination
        hosts = query.offset(skip).limit(limit).all()
        
        return hosts
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.get("/{host_id}", response_model=HostResponse)
async def get_host(host_id: str, db: Session = Depends(get_db_session)):
    """Get a specific host by ID"""
    try:
        host = db.query(Host).filter(Host.id == host_id).first()
        if not host:
            raise HTTPException(status_code=404, detail="Host not found")
        return host
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.get("/{host_id}/events")
async def get_host_events(
    host_id: str, 
    skip: int = 0, 
    limit: int = 100,
    db: Session = Depends(get_db_session)
):
    """Get events for a specific host"""
    try:
        # Check if host exists
        host = db.query(Host).filter(Host.id == host_id).first()
        if not host:
            raise HTTPException(status_code=404, detail="Host not found")
        
        # Get events for this host
        query = db.query(Event).filter(Event.host_id == host_id)
        query = query.order_by(desc(Event.timestamp))
        events = query.offset(skip).limit(limit).all()
        
        return events
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.get("/{host_id}/groups")
async def get_host_groups(host_id: str, db: Session = Depends(get_db_session)):
    """Get groups that a host belongs to"""
    try:
        # Check if host exists
        host = db.query(Host).filter(Host.id == host_id).first()
        if not host:
            raise HTTPException(status_code=404, detail="Host not found")
        
        # Get groups for this host
        query = db.query(HostGroupMembership).filter(HostGroupMembership.host_id == host_id)
        memberships = query.all()
        
        # Get group details
        group_ids = [membership.group_id for membership in memberships]
        from ..models.database import EventGroup
        groups = db.query(EventGroup).filter(EventGroup.id.in_(group_ids)).all()
        
        return groups
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.post("/", response_model=HostResponse)
async def create_host(host: HostCreate, db: Session = Depends(get_db_session)):
    """Create a new host"""
    try:
        # Create host in database
        db_host = Host(**host.dict())
        db.add(db_host)
        db.commit()
        db.refresh(db_host)
        
        return db_host
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")