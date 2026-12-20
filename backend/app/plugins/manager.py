"""
Plugin manager for AV data sources
"""
from typing import List, Dict, Any, Optional, Type
from .base import EventSourcePlugin, UnifiedEvent
from .defender import DefenderPlugin
from .bitdefender import BitdefenderPlugin

class PluginManager:
    """Manages AV data source plugins"""
    
    def __init__(self):
        self._plugins: Dict[str, EventSourcePlugin] = {}
        self._register_default_plugins()
    
    def _register_default_plugins(self):
        """Register default plugins"""
        self.register_plugin(DefenderPlugin())
        self.register_plugin(BitdefenderPlugin())
    
    def register_plugin(self, plugin: EventSourcePlugin):
        """Register a new plugin"""
        source_name = plugin.get_source_name()
        self._plugins[source_name] = plugin
    
    def get_plugin(self, source_name: str) -> Optional[EventSourcePlugin]:
        """Get a plugin by source name"""
        return self._plugins.get(source_name)
    
    def list_plugins(self) -> List[str]:
        """List all registered plugin source names"""
        return list(self._plugins.keys())
    
    def parse_event(self, source_name: str, raw_event: Dict[str, Any]) -> Optional[UnifiedEvent]:
        """Parse an event using the appropriate plugin"""
        plugin = self.get_plugin(source_name)
        if not plugin:
            return None
        
        try:
            parsed_data = plugin.parse_event(raw_event)
            return UnifiedEvent(**parsed_data)
        except Exception as e:
            # Log error but don't crash
            print(f"Error parsing event from {source_name}: {e}")
            return None
    
    def extract_host_identity(self, source_name: str, raw_event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract host identity using the appropriate plugin"""
        plugin = self.get_plugin(source_name)
        if not plugin:
            return None
        
        try:
            return plugin.extract_host_identity(raw_event)
        except Exception as e:
            print(f"Error extracting host identity from {source_name}: {e}")
            return None
    
    def normalize_severity(self, source_name: str, severity: Any) -> str:
        """Normalize severity using the appropriate plugin"""
        plugin = self.get_plugin(source_name)
        if not plugin:
            return 'medium'  # default
        
        try:
            return plugin.normalize_severity(severity)
        except Exception as e:
            print(f"Error normalizing severity for {source_name}: {e}")
            return 'medium'
    
    def normalize_event_type(self, source_name: str, event_type: Any) -> str:
        """Normalize event type using the appropriate plugin"""
        plugin = self.get_plugin(source_name)
        if not plugin:
            return 'unknown'
        
        try:
            return plugin.normalize_event_type(event_type)
        except Exception as e:
            print(f"Error normalizing event type for {source_name}: {e}")
            return 'unknown'

# Global plugin manager instance
plugin_manager = PluginManager()