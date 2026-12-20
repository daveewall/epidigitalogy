"""
Data ingestion service
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import asyncio
from ..plugins.manager import plugin_manager
from ..plugins.base import UnifiedEvent

class IngestionService:
    """Service for ingesting events from various AV sources"""
    
    def __init__(self):
        self.plugin_manager = plugin_manager
    
    async def ingest_event(self, source_name: str, raw_event: Dict[str, Any]) -> Optional[UnifiedEvent]:
        """Ingest a single event from a source"""
        return self.plugin_manager.parse_event(source_name, raw_event)
    
    async def ingest_batch(self, source_name: str, raw_events: List[Dict[str, Any]]) -> List[UnifiedEvent]:
        """Ingest a batch of events from a source"""
        events = []
        for raw_event in raw_events:
            unified_event = await self.ingest_event(source_name, raw_event)
            if unified_event:
                events.append(unified_event)
        return events
    
    async def process_defender_events(self, events: List[Dict[str, Any]]) -> List[UnifiedEvent]:
        """Process Microsoft Defender events"""
        return await self.ingest_batch("microsoft_defender", events)
    
    async def process_bitdefender_events(self, events: List[Dict[str, Any]]) -> List[UnifiedEvent]:
        """Process Bitdefender events"""
        return await self.ingest_batch("bitdefender", events)
    
    def extract_host_identity(self, source_name: str, raw_event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract host identity from raw event"""
        return self.plugin_manager.extract_host_identity(source_name, raw_event)
    
    def get_available_sources(self) -> List[str]:
        """Get list of available data sources"""
        return self.plugin_manager.list_plugins()
    
    def normalize_severity(self, source_name: str, severity: Any) -> str:
        """Normalize severity using source-specific logic"""
        return self.plugin_manager.normalize_severity(source_name, severity)
    
    def normalize_event_type(self, source_name: str, event_type: Any) -> str:
        """Normalize event type using source-specific logic"""
        return self.plugin_manager.normalize_event_type(source_name, event_type)

# Global ingestion service instance
ingestion_service = IngestionService()