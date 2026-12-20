"""
Bitdefender data source plugin
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import re
from .base import EventSourcePlugin, UnifiedEvent

class BitdefenderPlugin(EventSourcePlugin):
    """Plugin for Bitdefender GravityZone data sources"""
    
    # Event type mappings from Bitdefender documentation
    EVENT_TYPE_MAP = {
        'av': 'malware_detection',
        'atc': 'behavioral_detection', 
        'antiexploit': 'exploit_detection',
        'network': 'network_intrusion',
        'fw': 'firewall_event',
        'aph': 'anti_phishing',
        'uc': 'user_control',
        'dp': 'data_protection',
        'avc': 'advanced_threat_control',
        'exchange-malware': 'email_malware',
        'network-sandboxing': 'sandbox_detection',
        'ransomware-mitigation': 'ransomware_detection',
        'hd': 'host_detection',
        'modules': 'module_status',
        'registration': 'product_registration',
        'supa-update-status': 'update_status',
        'sva': 'server_sva',
        'sva-load': 'server_load',
        'task-status': 'task_status',
        'troubleshooting-activity': 'troubleshooting',
        'endpoint-moved-in': 'endpoint_moved',
        'endpoint-moved-out': 'endpoint_moved',
        'uninstall': 'uninstall',
        'install': 'install',
        'hwid-change': 'hardware_change',
        'network-monitor': 'network_monitoring',
        'new-incident': 'new_incident',
        'security-container-update-available': 'container_update'
    }
    
    # Severity mappings
    SEVERITY_MAP = {
        'low': 'low',
        'medium': 'medium',
        'high': 'high', 
        'critical': 'critical',
        'informational': 'low',
        'warning': 'medium',
        'error': 'high',
        'severe': 'critical'
    }
    
    def get_source_name(self) -> str:
        return "bitdefender"
    
    def parse_event(self, raw_event: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Bitdefender event from push notification"""
        
        # Handle nested message structure
        if 'message' in raw_event:
            return self._parse_push_notification(raw_event)
        else:
            # Generic parsing for other formats
            return self._parse_generic(raw_event)
    
    def _parse_push_notification(self, push_event: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Bitdefender push notification"""
        
        message = push_event.get('message', {})
        
        # Extract basic information
        event_type = message.get('event', message.get('type', ''))
        timestamp_str = message.get('timestamp', message.get('time', ''))
        
        # Parse timestamp
        timestamp = self._parse_timestamp(timestamp_str)
        
        # Map event type
        normalized_event_type = self.EVENT_TYPE_MAP.get(event_type, 'unknown')
        
        # Extract severity
        severity = self._extract_severity(message)
        
        # Extract threat information
        threat_name = message.get('malware_name', message.get('threat_name', message.get('detection_name', '')))
        threat_id = message.get('threat_id', message.get('detection_id', ''))
        
        # Extract file information
        file_path = message.get('file_path', message.get('path', ''))
        file_hash = message.get('hash', message.get('file_hash', ''))
        
        # Extract action taken
        action_taken = message.get('final_status', message.get('action', message.get('status', '')))
        
        # Build unified event
        unified = {
            'source_system': self.get_source_name(),
            'source_event_id': message.get('event_id', message.get('id', '')),
            'timestamp': timestamp,
            'event_type': normalized_event_type,
            'severity': severity,
            'threat_name': threat_name,
            'threat_id': threat_id,
            'category': self._extract_category(message),
            'action_taken': action_taken,
            'file_path': file_path,
            'file_hash_md5': self._extract_md5(file_hash),
            'file_hash_sha256': self._extract_sha256(file_hash),
            'process_context': self._extract_process_context(message),
            'user_context': self._extract_user_context(message),
            'network_context': self._extract_network_context(message),
            'raw_payload': push_event
        }
        
        return unified
    
    def _parse_generic(self, raw_event: Dict[str, Any]) -> Dict[str, Any]:
        """Parse generic Bitdefender event format"""
        
        # Try to extract common fields
        unified = {
            'source_system': self.get_source_name(),
            'source_event_id': raw_event.get('id', raw_event.get('event_id', '')),
            'timestamp': self._parse_timestamp(raw_event.get('timestamp', raw_event.get('time', ''))),
            'event_type': 'unknown',
            'severity': self.normalize_severity(raw_event.get('severity', raw_event.get('level', ''))),
            'threat_name': raw_event.get('threat_name', raw_event.get('malware_name', '')),
            'threat_id': raw_event.get('threat_id', ''),
            'category': raw_event.get('category', ''),
            'action_taken': raw_event.get('action', raw_event.get('status', '')),
            'file_path': raw_event.get('file_path', raw_event.get('path', '')),
            'file_hash_md5': raw_event.get('md5', ''),
            'file_hash_sha256': raw_event.get('sha256', ''),
            'process_context': {},
            'user_context': {},
            'network_context': {},
            'raw_payload': raw_event
        }
        
        # Try to map event type
        event_type = raw_event.get('event', raw_event.get('type', ''))
        if event_type:
            unified['event_type'] = self.normalize_event_type(event_type)
        
        return unified
    
    def extract_host_identity(self, raw_event: Dict[str, Any]) -> Dict[str, Any]:
        """Extract host identity from Bitdefender event"""
        
        # Extract host information
        hostname = None
        computer_id = None
        fqdn = None
        ip_address = None
        
        # From push notification message
        message = raw_event.get('message', {})
        hostname = message.get('computer_name', message.get('hostname', ''))
        computer_id = message.get('computer_id', '')
        fqdn = message.get('computer_fqdn', '')
        ip_address = message.get('computer_ip', '')
        
        # From top level (if present)
        if not hostname:
            hostname = raw_event.get('computer_name', raw_event.get('hostname', ''))
        if not computer_id:
            computer_id = raw_event.get('computer_id', '')
        if not fqdn:
            fqdn = raw_event.get('computer_fqdn', '')
        if not ip_address:
            ip_address = raw_event.get('computer_ip', '')
        
        # Extract user context
        user_context = {}
        if 'user' in message:
            user_context = message['user']
        
        return {
            'hostname': hostname,
            'computer_id': computer_id,
            'fqdn': fqdn,
            'ip_address': ip_address,
            'user_context': user_context
        }
    
    def normalize_severity(self, severity: Any) -> str:
        """Normalize Bitdefender severity to standard levels"""
        if isinstance(severity, str):
            severity_lower = severity.lower()
            for key, value in self.SEVERITY_MAP.items():
                if key in severity_lower:
                    return value
        
        # Handle numeric severity
        if isinstance(severity, (int, float)):
            if severity >= 8:
                return 'critical'
            elif severity >= 6:
                return 'high'
            elif severity >= 4:
                return 'medium'
            else:
                return 'low'
        
        return 'medium'  # default
    
    def normalize_event_type(self, event_type: Any) -> str:
        """Normalize Bitdefender event type"""
        if isinstance(event_type, str):
            event_type_lower = event_type.lower()
            for key, value in self.EVENT_TYPE_MAP.items():
                if key in event_type_lower:
                    return value
        
        return 'unknown'
    
    def _extract_severity(self, message: Dict[str, Any]) -> str:
        """Extract severity from message"""
        # Try different severity fields
        severity_fields = ['severity', 'level', 'risk', 'threat_level']
        
        for field in severity_fields:
            if field in message:
                return self.normalize_severity(message[field])
        
        # Try to infer from other fields
        if 'final_status' in message:
            status = message['final_status'].lower()
            if 'blocked' in status or 'quarantined' in status:
                return 'high'
            elif 'detected' in status:
                return 'medium'
        
        return 'medium'  # default
    
    def _extract_category(self, message: Dict[str, Any]) -> str:
        """Extract category from message"""
        # Try to determine category from event type and other fields
        event_type = message.get('event', message.get('type', ''))
        
        category_mappings = {
            'av': 'malware',
            'atc': 'behavioral_threat',
            'antiexploit': 'exploit',
            'network': 'network_threat',
            'fw': 'firewall',
            'aph': 'phishing',
            'uc': 'user_control',
            'dp': 'data_protection'
        }
        
        if event_type in category_mappings:
            return category_mappings[event_type]
        
        # Try to extract from threat name
        threat_name = message.get('malware_name', message.get('threat_name', ''))
        if threat_name:
            threat_lower = threat_name.lower()
            if 'trojan' in threat_lower:
                return 'trojan'
            elif 'ransomware' in threat_lower:
                return 'ransomware'
            elif 'worm' in threat_lower:
                return 'worm'
            elif 'adware' in threat_lower:
                return 'adware'
            else:
                return 'malware'
        
        return 'unknown'
    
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
                    '%Y-%m-%dT%H:%M:%S.%f',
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
    
    def _extract_process_context(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Extract process context from message"""
        context = {}
        
        # Common process fields
        process_fields = [
            'process_path', 'process_name', 'process_id', 'pid',
            'parent_process', 'command_line', 'detection_pid'
        ]
        
        for field in process_fields:
            if field in message:
                context[field] = message[field]
        
        return context
    
    def _extract_user_context(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Extract user context from message"""
        context = {}
        
        # Common user fields
        user_fields = ['user', 'username', 'user_id', 'sid']
        
        for field in user_fields:
            if field in message:
                context[field] = message[field]
        
        # Handle nested user object
        if 'user' in message and isinstance(message['user'], dict):
            context.update(message['user'])
        
        return context
    
    def _extract_network_context(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Extract network context from message"""
        context = {}
        
        # Common network fields
        network_fields = [
            'source_ip', 'destination_ip', 'src_ip', 'dst_ip',
            'source_port', 'destination_port', 'src_port', 'dst_port',
            'protocol', 'direction'
        ]
        
        for field in network_fields:
            if field in message:
                context[field] = message[field]
        
        return context
    
    def _extract_md5(self, file_hash: str) -> str:
        """Extract MD5 hash from combined hash field"""
        if not file_hash:
            return ''
        
        # Bitdefender sometimes combines hashes
        if len(file_hash) == 64:  # SHA256
            return ''
        elif len(file_hash) == 32:  # MD5
            return file_hash
        else:
            # Try to extract MD5 from combined format
            parts = file_hash.split(',')
            for part in parts:
                if len(part.strip()) == 32:
                    return part.strip()
        
        return ''
    
    def _extract_sha256(self, file_hash: str) -> str:
        """Extract SHA256 hash from combined hash field"""
        if not file_hash:
            return ''
        
        # Bitdefender sometimes combines hashes
        if len(file_hash) == 64:  # SHA256
            return file_hash
        elif len(file_hash) == 32:  # MD5
            return ''
        else:
            # Try to extract SHA256 from combined format
            parts = file_hash.split(',')
            for part in parts:
                if len(part.strip()) == 64:
                    return part.strip()
        
        return ''