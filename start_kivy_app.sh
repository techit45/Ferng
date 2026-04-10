#!/bin/bash

# Smart Oral Station - Kivy App Startup Script

echo "🏥 Starting Smart Oral Station Kivy App..."
echo ""

# Navigate to kivy_app directory
cd "$(dirname "$0")/kivy_app"

# Activate virtual environment (use backend's venv which has Kivy installed)
source ../backend/venv/bin/activate

# Export display for GUI (in case running over SSH)
export DISPLAY=:0

echo "✅ Environment ready"
echo ""
echo "🚀 Launching Kivy application..."
echo "   Window size: 800x480 (7-inch touchscreen)"
echo "   Backend: ws://localhost:8000/ws"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Run the Kivy app
python3 main.py

echo ""
echo "✅ Application stopped"
