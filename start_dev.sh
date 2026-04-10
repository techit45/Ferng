#!/bin/bash

# Smart Oral Station - Development Startup Script
# This script starts both backend and frontend for development

echo "=================================="
echo "Smart Oral Station - Dev Startup"
echo "=================================="
echo ""

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
BACKEND_DIR="$SCRIPT_DIR/backend"
FLUTTER_DIR="$SCRIPT_DIR/flutter_app"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo "Checking prerequisites..."

if ! command_exists python3; then
    echo -e "${RED}✗ Python 3 not found${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Python 3 found${NC}"

if ! command_exists flutter; then
    echo -e "${RED}✗ Flutter not found${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Flutter found${NC}"

echo ""

# Setup backend
echo "Setting up Python backend..."
cd "$BACKEND_DIR"

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing Python dependencies..."
pip install -q -r requirements.txt

echo -e "${GREEN}✓ Backend setup complete${NC}"
echo ""

# Setup Flutter
echo "Setting up Flutter app..."
cd "$FLUTTER_DIR"

echo "Getting Flutter dependencies..."
flutter pub get

echo -e "${GREEN}✓ Flutter setup complete${NC}"
echo ""

# Start backend in background
echo "Starting Python backend..."
cd "$BACKEND_DIR"
source venv/bin/activate
python main.py &
BACKEND_PID=$!

echo -e "${GREEN}✓ Backend started (PID: $BACKEND_PID)${NC}"
echo ""

# Wait for backend to be ready
echo "Waiting for backend to be ready..."
sleep 3

# Check if backend is running
if curl -s http://localhost:8000/ > /dev/null; then
    echo -e "${GREEN}✓ Backend is ready${NC}"
else
    echo -e "${RED}✗ Backend failed to start${NC}"
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

echo ""

# Start Flutter app
echo "Starting Flutter app..."
cd "$FLUTTER_DIR"
flutter run -d linux

# Cleanup on exit
echo ""
echo "Shutting down..."
kill $BACKEND_PID 2>/dev/null
echo -e "${GREEN}✓ Cleanup complete${NC}"
