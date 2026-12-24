#!/usr/bin/env python3
"""
Populate database with demo data from JSON files.

The demo JSON files already contain *unified* events (produced by
generate_demo_data.py -> plugin normalize path), so we insert them directly
instead of re-parsing them through the plugins. Re-parsing an already-normalized
event through the Defender plugin drops event_type (it re-maps from the raw
Windows Event Log shape and lands on 'unknown'), which breaks the chart colour
coding. We also normalise severity defensively so both paths stay consistent.
"""
import json
import os
import sys
import uuid
from datetime import datetime, timezone

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Set database URL to use SQLite in the project root
os.environ["DATABASE_URL"] = "sqlite:///./epidigitalogy.db"

from app.models.database import Base, Host, Event, HostMapping, EventGroup, HostGroupMembership, get_db_engine, get_db_session
from app.plugins.manager import derive_host_id, _HOST_ID_NAMESPACE

SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def extract_host_identity(ev):
    """Derive a host identity dict from a demo event's raw payload.

    Defender raw payload: {'System': {'Computer': ...}}
    Bitdefender raw payload: {'message': {'computer_name': ..., 'computer_id': ...}}
    Returns None when no identity is present.
    """
    rp = ev.get('raw_payload')
    if not isinstance(rp, dict):
        return None
    if 'System' in rp:
        sys_ = rp.get('System')
        if isinstance(sys_, dict):
            hostname = sys_.get('Computer')
            if hostname:
                return {'hostname': hostname}
    if 'message' in rp:
        msg = rp.get('message')
        if isinstance(msg, dict):
            hostname = msg.get('computer_name') or msg.get('computer_id')
            if hostname:
                ident = {}
                if msg.get('computer_name'):
                    ident['hostname'] = msg['computer_name']
                if msg.get('computer_id'):
                    ident['computer_id'] = msg['computer_id']
                return ident
    return None


def parse_timestamp(value):
    """Parse an ISO-8601 timestamp string into a datetime (SQLite-friendly)."""
    if value is None:
        return datetime.utcnow()
    if isinstance(value, datetime):
        return value
    s = str(value).strip()
    try:
        # datetime.fromisoformat handles 'Z' in Python 3.11+
        return datetime.fromisoformat(s.replace('Z', '+00:00')).replace(tzinfo=None)
    except ValueError:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return datetime.utcnow()


def normalize_severity(value):
    """Map any severity representation to low/medium/high/critical."""
    if isinstance(value, str):
        v = value.strip().lower()
        if v in SEVERITY_ORDER:
            return v
        if "crit" in v or v in ("severe", "urgent"):
            return "critical"
        if "high" in v or v in ("important", "major"):
            return "high"
        if "med" in v or v in ("warning", "moderate"):
            return "medium"
        if "low" in v or v in ("info", "informational"):
            return "low"
        return v or "unknown"
    if isinstance(value, (int, float)):
        if value >= 4:
            return "critical"
        if value == 3:
            return "high"
        if value == 2:
            return "medium"
        return "low"
    return "unknown"


def normalize_event_type(value):
    """Keep meaningful event types; collapse empty/unknown placeholders."""
    if value is None:
        return "unknown"
    v = str(value).strip().lower()
    return v if v and v != "unknown" else "unknown"


def insert_events(session, events, source_system):
    """Insert a list of already-unified demo events, grouping by host.

    The demo JSONs carry no host identity, so we derive one per event from the
    raw payload (Defender: System.Computer; Bitdefender: message.computer_name)
    and group events that share a hostname onto the same Host row. Events without
    any identity collapse onto a single 'unknown' host.
    """
    inserted = 0
    for ev in events:
        identity = extract_host_identity(ev)
        host_id = derive_host_id(identity) if identity else None
        if host_id is None:
            host_id = str(uuid.uuid5(_HOST_ID_NAMESPACE, "anonymous-host"))

        # Ensure a host row exists with identity metadata
        host = session.query(Host).filter(Host.id == host_id).first()
        if not host:
            host = Host(
                id=host_id,
                defender_hostname=identity.get("hostname"),
                bitdefender_computer_id=identity.get("computer_id"),
            )
            session.add(host)
            session.flush()

        db_event = Event(
            host_id=host.id,
            timestamp=parse_timestamp(ev.get("timestamp")),
            source_system=ev.get("source_system", source_system),
            source_event_id=ev.get("source_event_id"),
            event_type=normalize_event_type(ev.get("event_type")),
            severity=normalize_severity(ev.get("severity")),
            threat_name=ev.get("threat_name"),
            threat_id=ev.get("threat_id"),
            category=ev.get("category"),
            action_taken=ev.get("action_taken"),
            file_path=ev.get("file_path"),
            file_hash_md5=ev.get("file_hash_md5"),
            file_hash_sha256=ev.get("file_hash_sha256"),
            process_context=ev.get("process_context"),
            user_context=ev.get("user_context"),
            network_context=ev.get("network_context"),
            raw_payload=ev.get("raw_payload"),
        )
        session.add(db_event)
        inserted += 1
    return inserted


def populate_database():
    """Load demo data from JSON files into database."""
    print("📦 Populating database with demo data...")

    # First, ensure tables exist
    engine = get_db_engine()
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables ensured")

    # Load demo data
    demo_data_dir = os.path.join(os.path.dirname(__file__), 'demo_data')
    defender_file = os.path.join(demo_data_dir, 'defender_events.json')
    bitdefender_file = os.path.join(demo_data_dir, 'bitdefender_events.json')

    if not os.path.exists(defender_file):
        print("❌ Demo data not found. Run generate_demo_data.py first.")
        return False

    with open(defender_file, 'r') as f:
        defender_events = json.load(f)
    with open(bitdefender_file, 'r') as f:
        bitdefender_events = json.load(f)

    print(f"📊 Loaded {len(defender_events)} Defender events and {len(bitdefender_events)} Bitdefender events")

    session = get_db_session()

    try:
        n_def = insert_events(session, defender_events, "microsoft_defender")
        n_bit = insert_events(session, bitdefender_events, "bitdefender")

        session.commit()

        event_count = session.query(Event).count()
        host_count = session.query(Host).count()

        print("✅ Database populated successfully!")
        print(f"   Defender events inserted: {n_def}")
        print(f"   Bitdefender events inserted: {n_bit}")
        print(f"   Events: {event_count}")
        print(f"   Hosts: {host_count}")
        print(f"   Database: ./epidigitalogy.db")

        return True

    except Exception as e:
        session.rollback()
        print(f"❌ Error populating database: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        session.close()


if __name__ == "__main__":
    success = populate_database()
    sys.exit(0 if success else 1)