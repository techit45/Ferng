#!/bin/bash

# Smart Oral Station - Full System Launcher
# Starts Backend + Opens Web UI in Chromium

# Get the directory of this script
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Stop any existing instances first
echo "🔍 Checking for existing instances..."
if pgrep -f "python.*main.py" > /dev/null; then
    echo "   Found existing backend, stopping..."
    "$DIR/stop_web_ui.sh"
    sleep 2
fi

echo "🌐 Starting Smart Oral Station..."
echo ""

# Check if Chromium is installed
if ! command -v chromium &> /dev/null && ! command -v chromium-browser &> /dev/null; then
    echo "❌ Chromium not found. Installing..."
    sudo apt-get update
    sudo apt-get install -y chromium
fi

# Determine which chromium command to use
if command -v chromium &> /dev/null; then
    CHROMIUM_CMD="chromium"
else
    CHROMIUM_CMD="chromium-browser"
fi

# Set display
export DISPLAY=:0

echo "✅ Environment ready"
echo ""

# Start Backend
echo "🚀 Starting Backend server..."
cd "$DIR/backend"

# Activate virtual environment if exists
if [ -d "venv" ]; then
    echo "   Activating virtual environment..."
    source venv/bin/activate
elif [ -d "../venv" ]; then
    echo "   Activating virtual environment..."
    source ../venv/bin/activate
fi

# Start backend
python3 main.py > /tmp/smart_oral_backend.log 2>&1 &
BACKEND_PID=$!
echo "   Backend PID: $BACKEND_PID"

# Wait for backend to be ready (check if port 8000 is listening)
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

# Wait a bit more to be safe
sleep 2

echo ""
echo "🚀 Launching Web UI..."
echo "   URL: http://localhost:8000"
echo "   Mode: Normal Window"
echo ""
echo "Press Ctrl+W or close the browser to exit"
echo ""

# Launch Chromium in normal window mode
$CHROMIUM_CMD \
    --window-size=1280,720 \
    --window-position=0,0 \
    --new-window \
    --no-first-run \
    --touch-events=enabled \
    "http://localhost:8000" \
    2>/dev/null &

CHROMIUM_PID=$!

echo ""
echo "✅ System launched!"
echo "   Backend PID: $BACKEND_PID"
echo "   Browser PID: $CHROMIUM_PID"
echo ""
echo "Logs: /tmp/smart_oral_backend.log"
echo "To stop: kill $BACKEND_PID $CHROMIUM_PID"
