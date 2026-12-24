"""
Events API endpoints with database integration
"""
from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from uuid import UUID
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, and_, or_, func
from ..models.database import Event, Host, get_db_session
from ..services.ingestion import ingestion_service
from ..services.database import DatabaseService
from ..config import settings

router = APIRouter()

class EventBase(BaseModel):
    host_id: UUID
    timestamp: datetime
    source_system: str
    event_type: str
    severity: Optional[str] = None
    threat_name: Optional[str] = None
    threat_id: Optional[str] = None
    category: Optional[str] = None
    action_taken: Optional[str] = None
    file_path: Optional[str] = None
    file_hash_md5: Optional[str] = None
    file_hash_sha256: Optional[str] = None

class EventCreate(EventBase):
    pass

class EventResponse(EventBase):
    id: UUID
    created_at: datetime
    
    class Config:
        from_attributes = True

class EventIngestRequest(BaseModel):
    source_system: str
    events: List[dict]

@router.get("/", response_model=List[EventResponse])
async def get_events(
    skip: int = 0,
    limit: int = 100,
    host_id: Optional[str] = None,
    source_system: Optional[str] = None,
    event_type: Optional[str] = None,
    severity: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db_session)
):
    """Get events with filtering and pagination"""
    try:
        # Build query
        query = db.query(Event)
        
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
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.get("/{event_id}", response_model=EventResponse)
async def get_event(event_id: str, db: Session = Depends(get_db_session)):
    """Get a specific event by ID"""
    try:
        event = db.query(Event).filter(Event.id == event_id).first()
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        return event
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.post("/ingest")
async def ingest_events(request: EventIngestRequest, background_tasks: BackgroundTasks):
    """Ingest events from a data source"""
    try:
        # Process events using ingestion service
        unified_events = await ingestion_service.ingest_batch(
            request.source_system, 
            request.events
        )
        
        # Save to database
        if unified_events:
            db_service = DatabaseService()
            saved_count = db_service.save_events(unified_events)
        
        return {
            "message": f"Processed {len(unified_events)} events from {request.source_system}",
            "processed_events": len(unified_events),
            "saved_events": saved_count if unified_events else 0,
            "source_system": request.source_system
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion error: {str(e)}")

@router.post("/", response_model=EventResponse)
async def create_event(event: EventCreate, db: Session = Depends(get_db_session)):
    """Create a new event"""
    try:
        # Create event in database
        db_event = Event(**event.dict())
        db.add(db_event)
        db.commit()
        db.refresh(db_event)
        
        return db_event
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.get("/statistics/summary")
async def get_event_statistics(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db_session)
):
    """Get event statistics"""
    try:
        # Build base query
        query = db.query(Event)
        
        if start_date:
            query = query.filter(Event.timestamp >= start_date)
        if end_date:
            query = query.filter(Event.timestamp <= end_date)
        
        # Get counts by severity
        severity_counts = db.query(
            Event.severity, 
            func.count(Event.id)
        ).group_by(Event.severity).all()
        
        # Get counts by source system
        source_counts = db.query(
            Event.source_system,
            func.count(Event.id)
        ).group_by(Event.source_system).all()
        
        # Get counts by event type
        type_counts = db.query(
            Event.event_type,
            func.count(Event.id)
        ).group_by(Event.event_type).all()
        
        return {
            "total_events": query.count(),
            "by_severity": {severity: count for severity, count in severity_counts},
            "by_source": {source: count for source, count in source_counts},
            "by_type": {event_type: count for event_type, count in type_counts}
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")