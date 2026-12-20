#!/bin/bash

# Epidigitalogy Modern - Startup Script
# This script starts both the backend and frontend development servers

echo "🚀 Starting Epidigitalogy Modern..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo "📋 Checking prerequisites..."

if ! command_exists python3; then
    echo -e "${RED}❌ Python 3 is not installed${NC}"
    exit 1
fi

if ! command_exists node; then
    echo -e "${RED}❌ Node.js is not installed${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Prerequisites check passed${NC}"

# Setup backend
echo "🔧 Setting up backend..."
cd backend

if [ ! -d "venv" ]; then
    echo "📦 Creating Python virtual environment..."
    python3 -m venv venv
fi

echo "🐍 Activating virtual environment..."
source venv/bin/activate

echo "📚 Installing Python dependencies..."
pip install -r requirements.txt

echo "🗄️  Setting up database..."
# Note: You need to set up PostgreSQL separately
echo -e "${YELLOW}⚠️  Make sure PostgreSQL is running and configured${NC}"

echo -e "${GREEN}✅ Backend setup complete${NC}"

# Setup frontend
echo "🎨 Setting up frontend..."
cd ../frontend

echo "📦 Installing Node.js dependencies..."
npm install

echo -e "${GREEN}✅ Frontend setup complete${NC}"

# Start services
echo "🚀 Starting services..."

# Start backend in background
echo "🔧 Starting backend server..."
cd ../backend
source venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Wait for backend to start
echo "⏳ Waiting for backend to start..."
sleep 5

# Start frontend
echo "🎨 Starting frontend server..."
cd ../frontend
npm start &
FRONTEND_PID=$!

echo ""
echo -e "${GREEN}🎉 Epidigitalogy Modern is starting!${NC}"
echo ""
echo "📱 Frontend: http://localhost:3000"
echo "🔧 Backend API: http://localhost:8000"
echo "📚 API Documentation: http://localhost:8000/docs"
echo ""
echo "🛑 To stop all services, press Ctrl+C"
echo ""

# Wait for both processes
trap 'kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit' INT TERM
wait $BACKEND_PID $FRONTEND_PID