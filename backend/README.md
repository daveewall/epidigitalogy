# Epidigitalogy Modern - Backend

FastAPI backend for the modernized security monitoring dashboard.

## Setup

1. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up database:
```bash
# Create PostgreSQL database
createdb epidigitalogy

# Run migrations
psql epidigitalogy < migrations/001_initial_schema.sql
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env with your settings
```

5. Run the server:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
backend/
├── app/
│   ├── main.py           # FastAPI application
│   ├── config.py         # Configuration settings
│   ├── api/              # API routes
│   │   ├── auth.py       # Authentication endpoints
│   │   ├── events.py     # Events endpoints
│   │   ├── hosts.py      # Hosts endpoints
│   │   └── groups.py     # Groups endpoints
│   ├── models/           # Database models
│   ├── services/         # Business logic
│   └── plugins/          # AV source plugins
├── migrations/           # Database migrations
├── tests/               # Test files
└── requirements.txt      # Python dependencies
```

## Development

Run tests:
```bash
pytest
```

Run with auto-reload:
```bash
uvicorn app.main:app --reload
```