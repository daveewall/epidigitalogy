# Epidigitalogy Modern - Backend Architecture

## Overview

The backend is built with FastAPI and implements a plugin-based architecture for ingesting and normalizing security events from multiple antivirus data sources.

## Architecture Components

### 1. Plugin System (`app/plugins/`)

The plugin system provides a standardized way to parse events from different AV vendors:

- **`base.py`**: Abstract base class defining the plugin interface
- **`defender.py`**: Microsoft Defender event parsing plugin
- **`bitdefender.py`**: Bitdefender GravityZone event parsing plugin
- **`manager.py`**: Plugin manager for registering and using plugins

### 2. Service Layer (`app/services/`)

Business logic separated from API endpoints:

- **`ingestion.py`**: Event ingestion service using the plugin system
- **`database.py`**: Database operations service

### 3. Data Models (`app/models/`)

SQLAlchemy database models:

- **`database.py`**: All database models (Host, Event, HostMapping, EventGroup, User)

### 4. API Endpoints (`app/api/`)

FastAPI route handlers:

- **`auth.py`**: JWT authentication endpoints
- **`events.py`**: Events API with database integration
- **`hosts.py`**: Hosts API with database integration
- **`groups.py`**: Groups API with database integration

## Key Features

### Plugin Architecture

The plugin system allows easy addition of new AV data sources:

1. Inherit from `EventSourcePlugin` base class
2. Implement required methods for parsing events
3. Register the plugin with the plugin manager

### Unified Event Format

All events are normalized to a common format:

```python
class UnifiedEvent(BaseModel):
    source_system: str
    timestamp: datetime
    host_id: str
    event_type: str
    severity: str
    threat_name: Optional[str] = None
    # ... other fields
```

### Database Integration

The application uses PostgreSQL with SQLAlchemy ORM:

- Proper relationship modeling between hosts, events, and groups
- JSON columns for flexible context data
- UUID primary keys for all entities

## Data Flow

1. **Event Ingestion**: Raw events come in via API endpoints
2. **Plugin Processing**: Events are parsed and normalized by the appropriate plugin
3. **Database Storage**: Normalized events are stored in the database
4. **API Queries**: Events can be queried with filtering and pagination

## Current Status

- ✅ Epic 3, Story 3.1: FastAPI skeleton complete
- ✅ Epic 3, Story 3.2: Plugin architecture implemented
- ✅ Epic 3, Story 3.3: API endpoints with database integration
- 🔄 Epic 3, Story 3.4: JWT authentication (basic implementation complete)

## Next Steps

1. Complete authentication implementation (Story 3.4)
2. Add database migrations (Alembic)
3. Implement WebSocket support for real-time updates
4. Add comprehensive testing
5. Set up Docker containerization