"""
Demo data generator for testing the system
"""
import json
import random
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any
import sys
import os

# Add the backend app to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app.plugins.manager import plugin_manager
from app.services.ingestion import ingestion_service

class DemoDataGenerator:
    """Generate demo data for testing"""
    
    def __init__(self):
        self.defender_events = self._generate_defender_events()
        self.bitdefender_events = self._generate_bitdefender_events()
    
    def _generate_defender_events(self) -> List[Dict[str, Any]]:
        """Generate sample Microsoft Defender events"""
        events = []
        
        threat_names = ["Trojan:Win32/Emotet", "Ransomware:Win32/Locky", "Adware:Win32/BroadCast"]
        severities = ["low", "medium", "high", "critical"]
        event_ids = [1116, 1117, 1006, 1007, 1008, 1009]
        
        for i in range(50):
            event_id = random.choice(event_ids)
            severity = random.choice(severities)
            threat_name = random.choice(threat_names) if event_id in [1116, 1117] else None
            
            event = {
                "System": {
                    "EventID": event_id,
                    "Computer": f"DESKTOP-{1000 + i}",
                    "TimeCreated": {
                        "@Attributes": {
                            "SystemTime": (datetime.now() - timedelta(hours=random.randint(0, 24))).isoformat()
                        }
                    },
                    "Level": severity
                },
                "EventData": {
                    "Data": {
                        "Threat Name": {"@Attributes": {"#text": threat_name}} if threat_name else {},
                        "Path": {"@Attributes": {"#text": f"C:\\Users\\Test\\Downloads\\file_{i}.exe"}},
                        "Action Taken": {"@Attributes": {"#text": random.choice(["Quarantined", "Removed", "Allowed"])}},
                        "User Name": {"@Attributes": {"#text": f"user{i}@domain.com"}}
                    }
                }
            }
            events.append(event)
        
        return events
    
    def _generate_bitdefender_events(self) -> List[Dict[str, Any]]:
        """Generate sample Bitdefender events"""
        events = []
        
        event_types = ["av", "atc", "antiexploit", "network", "fw"]
        severities = ["low", "medium", "high", "critical"]
        malware_names = ["Trojan.Linux.Mirai", "RansomFile", "Adware.BroadCast"]
        
        for i in range(30):
            event_type = random.choice(event_types)
            severity = random.choice(severities)
            malware_name = random.choice(malware_names) if event_type == "av" else None
            
            event = {
                "message": {
                    "event": event_type,
                    "timestamp": (datetime.now() - timedelta(hours=random.randint(0, 24))).isoformat(),
                    "computer_name": f"BD-HOST-{1000 + i}",
                    "computer_id": f"BD{100000 + i:06d}",
                    "severity": severity,
                    "malware_name": malware_name,
                    "file_path": f"/home/user/downloads/file_{i}",
                    "final_status": random.choice(["blocked", "quarantined", "allowed"]),
                    "user": {"username": f"bduser{i}", "sid": f"S-1-5-21-{1000 + i}"}
                }
            }
            events.append(event)
        
        return events
    
    async def generate_all_events(self):
        """Generate and process all demo events"""
        print("🎭 Generating demo data...")
        
        # Process Defender events
        print("🛡️  Processing Microsoft Defender events...")
        defender_unified = await ingestion_service.process_defender_events(self.defender_events)
        print(f"   ✅ Processed {len(defender_unified)} Defender events")
        
        # Process Bitdefender events
        print("🔒 Processing Bitdefender events...")
        bitdefender_unified = await ingestion_service.process_bitdefender_events(self.bitdefender_events)
        print(f"   ✅ Processed {len(bitdefender_unified)} Bitdefender events")
        
        # Save to files for inspection
        self._save_demo_data(defender_unified, bitdefender_unified)
        
        return defender_unified, bitdefender_unified
    
    def _save_demo_data(self, defender_events, bitdefender_events):
        """Save demo data to files for inspection"""
        demo_dir = "/projects/epidigitalogy-modern/demo_data"
        os.makedirs(demo_dir, exist_ok=True)
        
        # Save Defender events
        with open(f"{demo_dir}/defender_events.json", 'w') as f:
            json.dump([event.dict() for event in defender_events], f, indent=2, default=str)
        
        # Save Bitdefender events
        with open(f"{demo_dir}/bitdefender_events.json", 'w') as f:
            json.dump([event.dict() for event in bitdefender_events], f, indent=2, default=str)
        
        # Save summary
        summary = {
            "generated_at": datetime.now().isoformat(),
            "defender_events": len(defender_events),
            "bitdefender_events": len(bitdefender_events),
            "total_events": len(defender_events) + len(bitdefender_events)
        }
        
        with open(f"{demo_dir}/summary.json", 'w') as f:
            json.dump(summary, f, indent=2)
        
        print(f"💾 Demo data saved to {demo_dir}/")

async def main():
    """Generate demo data"""
    generator = DemoDataGenerator()
    defender_events, bitdefender_events = await generator.generate_all_events()
    
    print("\n🎉 Demo data generation complete!")
    print(f"📊 Summary:")
    print(f"   Microsoft Defender events: {len(defender_events)}")
    print(f"   Bitdefender events: {len(bitdefender_events)}")
    print(f"   Total events: {len(defender_events) + len(bitdefender_events)}")
    print(f"\n📁 Files saved to: /projects/epidigitalogy-modern/demo_data/")

if __name__ == "__main__":
    asyncio.run(main())