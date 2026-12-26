#!/bin/bash
# Epidigitalogy - Start Development Environment
# This script starts both backend and frontend for local development

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

echo "🚀 Starting Epidigitalogy Development Environment"
echo "=================================================="

# Helper function to check if a port is in use and kill the process
kill_port_if_occupied() {
    local port=$1
    local service=$2
    local pids=$(lsof -ti:$port 2>/dev/null)
    
    if [ ! -z "$pids" ]; then
        echo "⚠️  Port $port is already in use by $service"
        echo "   Killing process(es): $pids"
        echo "$pids" | xargs kill -TERM 2>/dev/null || true
        sleep 1
        # Verify they're gone
        if lsof -ti:$port >/dev/null 2>&1; then
            echo "   Processes didn't die gracefully, forcing..."
            echo "$pids" | xargs kill -KILL 2>/dev/null || true
            sleep 1
        fi
        echo "✅ Port $port is now free"
    fi
}

# Check if database exists and has data
DB_PATH="$SCRIPT_DIR/epidigitalogy.db"
if [ ! -f "$DB_PATH" ]; then
    echo "📦 Database not found. Initializing..."
    cd "$BACKEND_DIR"
    export DATABASE_URL="sqlite:///../epidigitalogy.db"
    "$BACKEND_DIR/.venv/bin/python" -c "
from app.models.database import Base, get_db_engine
engine = get_db_engine()
Base.metadata.create_all(bind=engine)
print('✅ Database tables created')
"
fi

# Check if database has demo data
DB_SIZE=$(stat -f%z "$DB_PATH" 2>/dev/null || stat -c%s "$DB_PATH" 2>/dev/null || echo 0)
if [ "$DB_SIZE" -lt 10000 ]; then
    echo "📊 Database appears empty. Populating with demo data..."
    cd "$SCRIPT_DIR"
    export DATABASE_URL="sqlite:///./epidigitalogy.db"
    "$BACKEND_DIR/.venv/bin/python" populate_demo_db.py
fi

# Check and clear ports before starting services
kill_port_if_occupied 8000 "backend"
kill_port_if_occupied 3000 "frontend"

echo ""
echo "🔧 Starting backend server on http://127.0.0.1:8000"
echo "   Database: $DB_PATH"
echo ""

# Start backend
cd "$BACKEND_DIR"
export DATABASE_URL="sqlite:///../epidigitalogy.db"
"$BACKEND_DIR/.venv/bin/python" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload &
BACKEND_PID=$!

sleep 3

echo "🎨 Starting frontend server on http://127.0.0.1:3000"
echo ""

# Start frontend
cd "$FRONTEND_DIR"
npm start &
FRONTEND_PID=$!

echo ""
echo "✅ Development environment ready!"
echo "=================================================="
echo "Backend:  http://127.0.0.1:8000"
echo "Frontend: http://127.0.0.1:3000"
echo "API Docs: http://127.0.0.1:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers"
echo "=================================================="

# Wait for background processes
trap "kill -- -$$ 2>/dev/null; exit" INT TERM
wait