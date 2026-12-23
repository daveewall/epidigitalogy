"""
Demo data generator for testing the system

Sends sample events to the running backend's ingest API, so they land in
whichever database the app is using. Start the backend first. Each run adds
another batch of events.

Set API_URL if the backend is not on http://localhost:8000.
"""
import json
import os
import random
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List

API_URL = os.environ.get("API_URL", "http://localhost:8000").rstrip("/")
DEMO_DIR = Path(__file__).resolve().parent / "demo_data"


class IngestError(Exception):
    """The backend did not store the demo events"""


def ingest(source_system: str, events: List[Dict[str, Any]]) -> int:
    """Send events to the backend and return how many it saved"""
    request = urllib.request.Request(
        f"{API_URL}/api/events/ingest",
        data=json.dumps({"source_system": source_system, "events": events}).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            saved = json.load(response)["saved_events"]
    except urllib.error.HTTPError as e:
        raise IngestError(f"Backend returned {e.code}: {e.read().decode(errors='replace')}") from e
    except OSError as e:
        raise IngestError(f"Could not reach the backend at {API_URL} ({e}). Is it running?") from e
    if saved != len(events):
        raise IngestError(f"Backend saved only {saved} of {len(events)} {source_system} events")
    return saved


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
                        **({"Threat Name": {"@Attributes": {"#text": threat_name}}} if threat_name else {}),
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
    
    def load(self) -> int:
        """Send all demo events to the backend and return how many were saved"""
        print(f"🎭 Loading demo data into {API_URL}...")
        self._save_demo_data()

        defender_saved = ingest("microsoft_defender", self.defender_events)
        print(f"   ✅ Saved {defender_saved} Microsoft Defender events")

        bitdefender_saved = ingest("bitdefender", self.bitdefender_events)
        print(f"   ✅ Saved {bitdefender_saved} Bitdefender events")

        return defender_saved + bitdefender_saved

    def _save_demo_data(self):
        """Save the raw demo events to files for inspection"""
        DEMO_DIR.mkdir(exist_ok=True)
        for name, events in (
            ("defender_events", self.defender_events),
            ("bitdefender_events", self.bitdefender_events),
        ):
            (DEMO_DIR / f"{name}.json").write_text(json.dumps(events, indent=2))


def main() -> int:
    """Generate demo data"""
    try:
        total = DemoDataGenerator().load()
    except IngestError as e:
        print(f"❌ Demo data was not loaded. {e}", file=sys.stderr)
        return 1

    print(f"🎉 Saved {total} events. Refresh the dashboard to see them.")
    print(f"📁 Raw events: {DEMO_DIR}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
