#!/bin/bash

# Smart Oral Station - Backend Only
# Starts Backend server without opening browser

# Get the directory of this script
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Stop any existing instances first
echo "🔍 Checking for existing backend instances..."
if pgrep -f "python.*main.py" > /dev/null; then
    echo "   Found existing backend, stopping..."
    pkill -9 -f "python.*main.py"
    sleep 2
fi

echo "🚀 Starting Smart Oral Station Backend..."
echo ""

# Start Backend
cd "$DIR/backend"

# Activate virtual environment if exists
if [ -d "venv" ]; then
    echo "   Activating virtual environment..."
    source venv/bin/activate
elif [ -d "../venv" ]; then
    echo "   Activating virtual environment..."
    source ../venv/bin/activate
fi

# Start backend in background
echo "🚀 Launching backend server..."
nohup python3 main.py > /tmp/smart_oral_backend.log 2>&1 &
BACKEND_PID=$!

echo "   Backend PID: $BACKEND_PID"
echo ""

# Wait for backend to be ready
echo "⏳ Waiting for backend to start..."
for i in {1..30}; do
    if curl -s http://localhost:8000 > /dev/null 2>&1; then
        echo "✅ Backend is ready!"
        break
    fi
    sleep 1
    echo -n "."
done
echo ""
echo ""

# Get IP address
IP=$(hostname -I | awk '{print $1}')

echo "============================================================"
echo "✅ Backend Server Running!"
echo "============================================================"
echo "   PID: $BACKEND_PID"
echo "   Local URL:  http://localhost:8000"
echo "   Network URL: http://$IP:8000"
echo ""
echo "   Log file: /tmp/smart_oral_backend.log"
echo ""
echo "💡 Open the URL in your browser to use the system"
echo ""
echo "To stop: pkill -f 'python.*main.py'"
echo "View logs: tail -f /tmp/smart_oral_backend.log"
echo "============================================================"
