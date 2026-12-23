"""
Epidigitalogy Modern - Backend Application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .models.database import Base, get_db_engine

app = FastAPI(
    title="Epidigitalogy Modern API",
    description="Modern security monitoring dashboard API",
    version="0.1.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Create database tables on startup (SQLite fallback path)"""
    from .models.database import _DATABASE_URL
    if _DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(bind=get_db_engine())

@app.get("/")
async def root():
    return {"message": "Epidigitalogy Modern API", "version": "0.1.0"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

# Include routers
from .api import events, hosts, groups, auth

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(events.router, prefix="/api/events", tags=["events"])
app.include_router(hosts.router, prefix="/api/hosts", tags=["hosts"])
app.include_router(groups.router, prefix="/api/groups", tags=["groups"])