#!/bin/bash

# Epidigitalogy Modern - Local Setup and Demo
# This script sets up the complete system for local testing

set -e  # Exit on any error

echo "🚀 Epidigitalogy Modern - Local Setup"
echo "====================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo -e "${BLUE}📋 Checking prerequisites...${NC}"

if ! command_exists python3; then
    echo -e "${RED}❌ Python 3 is not installed${NC}"
    exit 1
fi

if ! command_exists node; then
    echo -e "${RED}❌ Node.js is not installed${NC}"
    exit 1
fi

if ! command_exists psql; then
    echo -e "${YELLOW}⚠️  PostgreSQL client not found - you'll need to set up the database manually${NC}"
fi

echo -e "${GREEN}✅ Prerequisites check passed${NC}"

# Setup database
echo -e "${BLUE}🗄️  Setting up database...${NC}"

# Try to create database and run migrations
if command_exists createdb && command_exists psql; then
    echo "Creating database..."
    createdb epidigitalogy_demo 2>/dev/null || echo "Database might already exist"
    
    echo "Running migrations..."
    psql epidigitalogy_demo < backend/migrations/001_initial_schema.sql 2>/dev/null || echo "Migration might already be applied"
    
    echo -e "${GREEN}✅ Database setup complete${NC}"
else
    echo -e "${YELLOW}⚠️  PostgreSQL tools not available - please set up database manually${NC}"
fi

# Setup backend
echo -e "${BLUE}🔧 Setting up backend...${NC}"

cd backend

if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing Python dependencies..."
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cat > .env << EOF
DATABASE_URL=postgresql://localhost/epidigitalogy_demo
SECRET_KEY=***
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
EOF
    echo -e "${GREEN}✅ Created .env file${NC}"
fi

echo -e "${GREEN}✅ Backend setup complete${NC}"

# Setup frontend
echo -e "${BLUE}🎨 Setting up frontend...${NC}"

cd ../frontend

echo "Installing Node.js dependencies..."
npm install

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cat > .env << EOF
REACT_APP_API_URL=http://localhost:8000
EOF
    echo -e "${GREEN}✅ Created .env file${NC}"
fi

echo -e "${GREEN}✅ Frontend setup complete${NC}"

# Start services
echo -e "${BLUE}🚀 Starting services...${NC}"

# Start backend in background
echo "Starting backend server..."
cd ../backend
source venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Wait for backend to start
echo "Waiting for backend to start..."
sleep 8

# Start frontend
echo "Starting frontend server..."
cd ../frontend
npm start &
FRONTEND_PID=$!

# Wait for services to be ready
echo "Waiting for services to be ready..."
sleep 10

echo ""
echo -e "${GREEN}🎉 Epidigitalogy Modern is now running!${NC}"
echo ""
echo "📱 Frontend Dashboard: http://localhost:3000"
echo "🔧 Backend API: http://localhost:8000"
echo "📚 API Documentation: http://localhost:8000/docs"
echo "🔍 Alternative Docs: http://localhost:8000/redoc"
echo ""
echo "🔐 Demo Login:"
echo "   Username: admin"
echo "   Password: admin"
echo ""
echo "🎭 Demo Data:"
echo "   Run 'python generate_demo_data.py' to populate the system with sample events"
echo ""
echo "🛑 To stop all services, press Ctrl+C"
echo ""

# Generate demo data if requested
read -p "🎭 Generate demo data? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Generating demo data..."
    cd ..
    if ! python generate_demo_data.py; then
        echo -e "${RED}❌ Demo data was not loaded (see the error above)${NC}"
    fi
fi

# Wait for both processes
trap 'kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit' INT TERM
wait $BACKEND_PID $FRONTEND_PID