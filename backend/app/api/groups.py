"""
Event Groups API endpoints with database integration
"""
from fastapi import APIRouter, HTTPException, Depends
from uuid import UUID
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc
from ..models.database import EventGroup, HostGroupMembership, Host, get_db_session

router = APIRouter()

class GroupBase(BaseModel):
    name: str
    description: Optional[str] = None
    group_type: Optional[str] = None
    parent_group_id: Optional[UUID] = None

class GroupCreate(GroupBase):
    pass

class GroupResponse(GroupBase):
    id: UUID
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

@router.get("/", response_model=List[GroupResponse])
async def get_groups(
    skip: int = 0, 
    limit: int = 100,
    db: Session = Depends(get_db_session)
):
    """Get all event groups"""
    try:
        # Build query
        query = db.query(EventGroup)
        
        # Order by name
        query = query.order_by(asc(EventGroup.name))
        
        # Apply pagination
        groups = query.offset(skip).limit(limit).all()
        
        return groups
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.get("/{group_id}", response_model=GroupResponse)
async def get_group(group_id: str, db: Session = Depends(get_db_session)):
    """Get a specific group by ID"""
    try:
        group = db.query(EventGroup).filter(EventGroup.id == group_id).first()
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")
        return group
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.post("/", response_model=GroupResponse)
async def create_group(group: GroupCreate, db: Session = Depends(get_db_session)):
    """Create a new event group"""
    try:
        # Create group in database
        db_group = EventGroup(**group.dict())
        db.add(db_group)
        db.commit()
        db.refresh(db_group)
        
        return db_group
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.delete("/{group_id}")
async def delete_group(group_id: str, db: Session = Depends(get_db_session)):
    """Delete a group and all its host memberships"""
    try:
        # Check if group exists
        group = db.query(EventGroup).filter(EventGroup.id == group_id).first()
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")
        
        # Delete all host memberships for this group
        db.query(HostGroupMembership).filter(HostGroupMembership.group_id == group_id).delete()
        
        # Delete the group
        db.delete(group)
        db.commit()
        
        return {"message": "Group deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.delete("/{group_id}")
async def delete_group(group_id: str, db: Session = Depends(get_db_session)):
    """Delete a group and its host-group memberships.

    Removes:
    - the EventGroup row with this id
    - all HostGroupMembership rows referencing this group
    - reparents any child groups (parent_group_id == group_id) to NULL so
      hierarchical grouping is preserved instead of orphaning children
    """
    try:
        group = db.query(EventGroup).filter(EventGroup.id == group_id).first()
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")

        # Remove memberships referencing this group
        db.query(HostGroupMembership).filter(
            HostGroupMembership.group_id == group_id
        ).delete(synchronize_session=False)

        # Reparent child groups to keep hierarchy intact
        db.query(EventGroup).filter(
            EventGroup.parent_group_id == group_id
        ).update({"parent_group_id": None}, synchronize_session=False)

        db.delete(group)
        db.commit()

        return {"message": "Group deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.get("/{group_id}/hosts")
async def get_group_hosts(
    group_id: str, 
    skip: int = 0, 
    limit: int = 100,
    db: Session = Depends(get_db_session)
):
    """Get hosts in a specific group"""
    try:
        # Check if group exists
        group = db.query(EventGroup).filter(EventGroup.id == group_id).first()
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")
        
        # Get hosts in this group
        query = db.query(HostGroupMembership).filter(HostGroupMembership.group_id == group_id)
        memberships = query.all()
        
        # Get host details
        host_ids = [membership.host_id for membership in memberships]
        hosts = db.query(Host).filter(Host.id.in_(host_ids)).all()
        
        return hosts
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.post("/{group_id}/hosts/{host_id}")
async def add_host_to_group(
    group_id: str, 
    host_id: str, 
    db: Session = Depends(get_db_session)
):
    """Add a host to a group"""
    try:
        # Check if group and host exist
        group = db.query(EventGroup).filter(EventGroup.id == group_id).first()
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")
        
        host = db.query(Host).filter(Host.id == host_id).first()
        if not host:
            raise HTTPException(status_code=404, detail="Host not found")
        
        # Check if membership already exists
        existing = db.query(HostGroupMembership).filter(
            HostGroupMembership.group_id == group_id,
            HostGroupMembership.host_id == host_id
        ).first()
        
        if existing:
            raise HTTPException(status_code=400, detail="Host is already a member of this group")
        
        # Create membership
        membership = HostGroupMembership(group_id=group_id, host_id=host_id)
        db.add(membership)
        db.commit()
        
        return {"message": "Host added to group successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@router.delete("/{group_id}/hosts/{host_id}")
async def remove_host_from_group(
    group_id: str, 
    host_id: str, 
    db: Session = Depends(get_db_session)
):
    """Remove a host from a group"""
    try:
        # Find and delete membership
        membership = db.query(HostGroupMembership).filter(
            HostGroupMembership.group_id == group_id,
            HostGroupMembership.host_id == host_id
        ).first()
        
        if not membership:
            raise HTTPException(status_code=404, detail="Host is not a member of this group")
        
        db.delete(membership)
        db.commit()
        
        return {"message": "Host removed from group successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")