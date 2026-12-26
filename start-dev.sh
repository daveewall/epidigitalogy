#!/bin/bash
# Epidigitalogy - Start Development Environment
# This script starts both backend and frontend for local development

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

echo "🚀 Starting Epidigitalogy Development Environment"
echo "=================================================="

# Helper function to check if a port is in use (portable, no lsof/ss/fuser)
port_in_use() {
    local port=$1
    # Try bash built-in TCP probe first
    if (echo > /dev/tcp/127.0.0.1/$port) 2>/dev/null; then
        return 0  # Port is in use
    fi
    return 1  # Port is free
}

# Helper to find PID listening on a port by scanning /proc/net/tcp
get_port_pid() {
    local port=$1
    local hex_port=$(printf '%04X' $port)
    # Scan /proc/net/tcp for matching local address (port in hex)
    local line=$(grep ":$hex_port " /proc/net/tcp 2>/dev/null | head -1)
    if [ -n "$line" ]; then
        # Extract inode from the line (column 10)
        local inode=$(echo "$line" | awk '{print $10}')
        # Find process owning this inode
        local pid=$(find /proc/[0-9]*/fd -lname "socket:\[$inode\]" 2>/dev/null | head -1 | cut -d'/' -f3)
        echo "$pid"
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
kill_port_if_occupied() {
    local port=$1
    local service=$2
    
    if port_in_use $port; then
        echo "⚠️  Port $port is already in use by $service"
        local pid=$(get_port_pid $port)
        if [ -n "$pid" ]; then
            echo "   Killing process $pid"
            kill -TERM $pid 2>/dev/null || true
            sleep 1
            # Verify it's gone
            if port_in_use $port; then
                echo "   Process didn't die gracefully, forcing..."
                kill -KILL $pid 2>/dev/null || true
                sleep 1
            fi
        else
            echo "   Could not find PID, attempting to kill by port..."
            # Fallback: try to kill any process on this port (may not work in all environments)
            pkill -f ":$port" 2>/dev/null || true
            sleep 1
        fi
        
        if ! port_in_use $port; then
            echo "✅ Port $port is now free"
        else
            echo "❌ Port $port is still occupied. Please kill manually and retry."
            exit 1
        fi
    fi
}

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

# Verify backend is actually up
if ! port_in_use 8000; then
    echo "❌ Backend failed to start on port 8000"
    exit 1
fi

echo "🎨 Starting frontend server on http://127.0.0.1:3000"
echo ""

# Start frontend
cd "$FRONTEND_DIR"
npm start &
FRONTEND_PID=$!

sleep 5

# Verify frontend is actually up
if ! port_in_use 3000; then
    echo "❌ Frontend failed to start on port 3000"
    kill $BACKEND_PID 2>/dev/null || true
    exit 1
fi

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
# Kill both tracked PIDs and their children on Ctrl+C
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; pkill -P $BACKEND_PID 2>/dev/null; pkill -P $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait