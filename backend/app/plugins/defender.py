"""
Microsoft Defender data source plugin
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import re
from .base import EventSourcePlugin, UnifiedEvent

class DefenderPlugin(EventSourcePlugin):
    """Plugin for Microsoft Defender data sources"""
    
    # Defender event ID mappings
    DETECTION_EVENT_IDS = {1116, 1117, 1006, 1007, 1008, 1009, 1013, 1015}
    OPERATIONAL_EVENT_IDS = {1000, 1001, 1002, 1005, 1010, 1011, 1012}
    TAMPER_PROTECTION_IDS = {5000, 5001, 5008, 5009}
    
    # Severity mappings
    SEVERITY_MAP = {
        'low': 'low',
        'medium': 'medium', 
        'high': 'high',
        'critical': 'critical',
        'severe': 'critical',
        'warning': 'medium',
        'information': 'low'
    }
    
    # Event type mappings
    EVENT_TYPE_MAP = {
        1116: 'malware_detection',
        1117: 'malware_action',
        1006: 'real_time_protection',
        1007: 'real_time_protection',
        1008: 'real_time_protection',
        1009: 'real_time_protection',
        1013: 'real_time_protection',
        1015: 'network_protection',
        1150: 'tamper_protection',
        5007: 'tamper_protection',
        1000: 'service_status',
        1001: 'service_status',
        1002: 'service_status',
        1005: 'signature_update',
        1010: 'signature_update',
        1011: 'signature_update',
        1012: 'signature_update',
        1106: 'platform_update',
        1107: 'platform_update',
        1108: 'platform_update',
        1109: 'platform_update',
        1118: 'platform_update',
        1119: 'platform_update',
        1121: 'platform_update',
        1122: 'platform_update',
        1123: 'platform_update',
        1124: 'platform_update',
        1125: 'platform_update',
        1126: 'platform_update',
        5000: 'tamper_protection',
        5001: 'tamper_protection',
        5008: 'tamper_protection',
        5009: 'tamper_protection'
    }
    
    def get_source_name(self) -> str:
        return "microsoft_defender"
    
    def parse_event(self, raw_event: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Microsoft Defender event from Windows Event Log or CSV"""
        
        # Handle different input formats
        if 'EventData' in raw_event:
            return self._parse_event_log_entry(raw_event)
        elif 'Threat ID' in raw_event:
            return self._parse_csv_export(raw_event)
        else:
            # Generic parsing for unknown formats
            return self._parse_generic(raw_event)
    
    def _parse_event_log_entry(self, event_log: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Windows Event Log entry"""
        
        system = event_log.get('System', {})
        event_data = event_log.get('EventData', {})
        
        # Extract basic information
        event_id = int(system.get('EventID', 0))
        time_created = system.get('TimeCreated', {}).get('@Attributes', {})
        timestamp_str = time_created.get('SystemTime', '')
        
        # Parse timestamp
        try:
            timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        except:
            timestamp = datetime.utcnow()
        
        # Extract event data
        data_dict = {}
        if isinstance(event_data, dict):
            data = event_data.get('Data', {})
            if isinstance(data, dict):
                for key, value in data.items():
                    if isinstance(value, dict) and '@Attributes' in value:
                        data_dict[key] = value['@Attributes'].get('#text', '')
                    else:
                        data_dict[key] = str(value)
        
        # Map to unified format
        unified = {
            'source_system': self.get_source_name(),
            'source_event_id': str(event_id),
            'timestamp': timestamp,
            'event_type': self.EVENT_TYPE_MAP.get(event_id, 'unknown'),
            'severity': self._extract_severity(event_log),
            'threat_name': data_dict.get('Threat Name', data_dict.get('threat_name', '')),
            'threat_id': data_dict.get('Threat ID', data_dict.get('threat_id', '')),
            'category': data_dict.get('Category', data_dict.get('category', '')),
            'action_taken': data_dict.get('Action Taken', data_dict.get('action_taken', '')),
            'file_path': data_dict.get('Path', data_dict.get('path', '')),
            'file_hash_md5': data_dict.get('MD5', data_dict.get('md5', '')),
            'file_hash_sha256': data_dict.get('SHA256', data_dict.get('sha256', '')),
            'process_context': self._extract_process_context(data_dict),
            'user_context': self._extract_user_context(data_dict),
            'network_context': self._extract_network_context(data_dict),
            'raw_payload': event_log
        }
        
        return unified
    
    def _parse_csv_export(self, csv_record: Dict[str, Any]) -> Dict[str, Any]:
        """Parse CSV export from Microsoft Defender"""
        
        # Map CSV fields to unified format
        unified = {
            'source_system': self.get_source_name(),
            'source_event_id': csv_record.get('Threat ID', ''),
            'timestamp': self._parse_timestamp(csv_record.get('Detection Time', '')),
            'event_type': 'malware_detection',
            'severity': self.normalize_severity(csv_record.get('Severity', '')),
            'threat_name': csv_record.get('Threat', ''),
            'threat_id': csv_record.get('Threat ID', ''),
            'category': csv_record.get('Category', ''),
            'action_taken': csv_record.get('Action Success', ''),
            'file_path': csv_record.get('Path', ''),
            'file_hash_md5': csv_record.get('SHA1', ''),  # CSV uses SHA1, not MD5
            'file_hash_sha256': csv_record.get('SHA256', ''),
            'process_context': self._extract_process_context_from_csv(csv_record),
            'user_context': self._extract_user_context_from_csv(csv_record),
            'network_context': self._extract_network_context_from_csv(csv_record),
            'raw_payload': csv_record
        }
        
        return unified
    
    def _parse_generic(self, raw_event: Dict[str, Any]) -> Dict[str, Any]:
        """Parse generic/unknown event format"""
        
        # Try to extract common fields
        unified = {
            'source_system': self.get_source_name(),
            'source_event_id': raw_event.get('id', raw_event.get('event_id', '')),
            'timestamp': self._parse_timestamp(raw_event.get('timestamp', raw_event.get('time_created', ''))),
            'event_type': 'unknown',
            'severity': self.normalize_severity(raw_event.get('severity', raw_event.get('level', ''))),
            'threat_name': raw_event.get('threat_name', raw_event.get('threat', '')),
            'threat_id': raw_event.get('threat_id', ''),
            'category': raw_event.get('category', ''),
            'action_taken': raw_event.get('action', raw_event.get('action_taken', '')),
            'file_path': raw_event.get('path', raw_event.get('file_path', '')),
            'file_hash_md5': raw_event.get('md5', ''),
            'file_hash_sha256': raw_event.get('sha256', ''),
            'process_context': {},
            'user_context': {},
            'network_context': {},
            'raw_payload': raw_event
        }
        
        return unified
    
    def extract_host_identity(self, raw_event: Dict[str, Any]) -> Dict[str, Any]:
        """Extract host identity from Defender event"""
        
        # Try multiple sources for hostname
        hostname = None
        host_id = None
        
        # From Windows Event Log
        if 'System' in raw_event:
            system = raw_event['System']
            hostname = system.get('Computer', '')
        
        # From CSV export
        if 'Source Resource' in raw_event:
            hostname = raw_event.get('Source Resource', '')
        
        # From generic fields
        if not hostname:
            hostname = raw_event.get('hostname', raw_event.get('host_name', raw_event.get('Computer', '')))
        
        # Extract user context
        user_context = {}
        if 'User Name' in raw_event:
            user_context['username'] = raw_event.get('User Name', '')
        if 'SID' in raw_event:
            user_context['sid'] = raw_event.get('SID', '')
        
        return {
            'hostname': hostname,
            'host_id': host_id,
            'user_context': user_context
        }
    
    def normalize_severity(self, severity: Any) -> str:
        """Normalize Defender severity to standard levels"""
        if isinstance(severity, str):
            severity_lower = severity.lower()
            for key, value in self.SEVERITY_MAP.items():
                if key in severity_lower:
                    return value
        
        # Handle numeric severity (if present)
        if isinstance(severity, (int, float)):
            if severity >= 4:
                return 'critical'
            elif severity >= 3:
                return 'high'
            elif severity >= 2:
                return 'medium'
            else:
                return 'low'
        
        return 'medium'  # default
    
    def normalize_event_type(self, event_type: Any) -> str:
        """Normalize Defender event type"""
        if isinstance(event_type, int):
            return self.EVENT_TYPE_MAP.get(event_type, 'unknown')
        elif isinstance(event_type, str):
            # Try to map string event types
            event_type_lower = event_type.lower()
            if 'malware' in event_type_lower or 'threat' in event_type_lower:
                return 'malware_detection'
            elif 'firewall' in event_type_lower or 'network' in event_type_lower:
                return 'network_protection'
            elif 'tamper' in event_type_lower:
                return 'tamper_protection'
            elif 'update' in event_type_lower or 'signature' in event_type_lower:
                return 'signature_update'
            else:
                return 'unknown'
        
        return 'unknown'
    
    def _extract_severity(self, event_log: Dict[str, Any]) -> str:
        """Extract severity from event log"""
        level = event_log.get('System', {}).get('Level', '')
        return self.normalize_severity(level)
    
    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """Parse timestamp string to datetime"""
        if not timestamp_str:
            return datetime.utcnow()
        
        try:
            # Try ISO format first
            return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        except:
            try:
                # Try common formats
                formats = [
                    '%Y-%m-%d %H:%M:%S',
                    '%Y-%m-%dT%H:%M:%S',
                    '%m/%d/%Y %H:%M:%S',
                    '%d/%m/%Y %H:%M:%S'
                ]
                for fmt in formats:
                    try:
                        return datetime.strptime(timestamp_str, fmt)
                    except:
                        continue
            except:
                pass
        
        return datetime.utcnow()
    
    def _extract_process_context(self, data_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Extract process context from event data"""
        context = {}
        
        # Common process fields
        process_fields = [
            'Process Name', 'process_name', 'Process ID', 'process_id',
            'Command Line', 'command_line', 'Parent Process', 'parent_process'
        ]
        
        for field in process_fields:
            if field in data_dict:
                context[field.lower().replace(' ', '_')] = data_dict[field]
        
        return context
    
    def _extract_user_context(self, data_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Extract user context from event data"""
        context = {}
        
        # Common user fields
        user_fields = [
            'User Name', 'user_name', 'SID', 'sid', 'Domain', 'domain'
        ]
        
        for field in user_fields:
            if field in data_dict:
                context[field.lower().replace(' ', '_')] = data_dict[field]
        
        return context
    
    def _extract_network_context(self, data_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Extract network context from event data"""
        context = {}
        
        # Common network fields
        network_fields = [
            'Source Resource', 'source_resource', 'Destination Resource', 'destination_resource',
            'Direction', 'direction', 'Protocol', 'protocol'
        ]
        
        for field in network_fields:
            if field in data_dict:
                context[field.lower().replace(' ', '_')] = data_dict[field]
        
        return context
    
    def _extract_process_context_from_csv(self, csv_record: Dict[str, Any]) -> Dict[str, Any]:
        """Extract process context from CSV record"""
        context = {}
        
        process_fields = [
            'Source process name', 'Source process GUID', 'Process Name'
        ]
        
        for field in process_fields:
            if field in csv_record:
                context[field.lower().replace(' ', '_')] = csv_record[field]
        
        return context
    
    def _extract_user_context_from_csv(self, csv_record: Dict[str, Any]) -> Dict[str, Any]:
        """Extract user context from CSV record"""
        context = {}
        
        user_fields = ['User Name', 'User', 'SID', 'SID Name']
        
        for field in user_fields:
            if field in csv_record:
                context[field.lower().replace(' ', '_')] = csv_record[field]
        
        return context
    
    def _extract_network_context_from_csv(self, csv_record: Dict[str, Any]) -> Dict[str, Any]:
        """Extract network context from CSV record"""
        context = {}
        
        network_fields = ['Source Resource', 'Destination Resource', 'Direction']
        
        for field in network_fields:
            if field in csv_record:
                context[field.lower().replace(' ', '_')] = csv_record[field]
        
        return context