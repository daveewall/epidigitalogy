"""
Base plugin interface for AV data sources
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel

class EventSourcePlugin(ABC):
    """Abstract base class for all AV event source plugins"""
    
    @abstractmethod
    def get_source_name(self) -> str:
        """Return the name of this data source"""
        pass
    
    @abstractmethod
    def parse_event(self, raw_event: Dict[str, Any]) -> Dict[str, Any]:
        """Parse a raw event from this source into unified format"""
        pass
    
    @abstractmethod
    def extract_host_identity(self, raw_event: Dict[str, Any]) -> Dict[str, Any]:
        """Extract host identity information from raw event"""
        pass
    
    @abstractmethod
    def normalize_severity(self, severity: Any) -> str:
        """Normalize severity to standard levels (low, medium, high, critical)"""
        pass
    
    @abstractmethod
    def normalize_event_type(self, event_type: Any) -> str:
        """Normalize event type to standard categories"""
        pass

class UnifiedEvent(BaseModel):
    """Standardized event format across all sources"""
    source_system: str
    source_event_id: Optional[str] = None
    timestamp: datetime
    host_id: str
    event_type: str
    severity: str
    threat_name: Optional[str] = None
    threat_id: Optional[str] = None
    category: Optional[str] = None
    action_taken: Optional[str] = None
    file_path: Optional[str] = None
    file_hash_md5: Optional[str] = None
    file_hash_sha256: Optional[str] = None
    process_context: Optional[Dict[str, Any]] = None
    user_context: Optional[Dict[str, Any]] = None
    network_context: Optional[Dict[str, Any]] = None
    raw_payload: Dict[str, Any]
