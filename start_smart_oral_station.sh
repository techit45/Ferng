#!/bin/bash

# Smart Oral Station Launcher
# Starts both Backend and Frontend with one click

# Get script directory
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "🚀 Starting Smart Oral Station..."

# Stop any existing instances first
echo "🛑 Stopping existing instances..."
./stop_web_ui.sh 2>/dev/null

# Wait a moment
sleep 2

# Start the system
echo "✨ Launching Smart Oral Station..."
./start_web_ui.sh

# Get the PID of the background process
BACKEND_PID=$!

echo ""
echo "✅ Smart Oral Station is now running!"
echo "   Backend PID: $BACKEND_PID"
echo "   Access at: http://localhost:8000"
echo ""
echo "Press Enter to stop the system..."
read

# Stop the system when user presses Enter
echo "🛑 Stopping..."
./stop_web_ui.sh

echo "✅ Stopped!"
sleep 2
