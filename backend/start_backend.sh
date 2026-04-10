#!/bin/bash

# Smart Oral Station - Backend Startup Script for Raspberry Pi
# This script handles system package imports and starts the backend

echo "🏥 Starting Smart Oral Station Backend..."
echo ""

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv --system-site-packages
fi

# Activate virtual environment with system site packages
source venv/bin/activate

# Install Python packages (without OpenCV - using system package)
echo "Installing Python dependencies..."
pip install -q fastapi uvicorn[standard] python-socketio aiohttp python-multipart RPi.GPIO

echo ""
echo "✅ Dependencies ready"
echo ""
echo "🚀 Starting backend server..."
echo "   URL: http://0.0.0.0:8000"
echo "   WebSocket: ws://0.0.0.0:8000/ws"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Run the server
python main.py
