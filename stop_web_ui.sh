#!/bin/bash

# Stop Smart Oral Station (Backend + Web UI)

echo "🛑 Stopping Smart Oral Station..."

# Force kill backend (Python FastAPI) - use -9 to ensure it stops
pkill -9 -f "python.*main.py"

# Force kill chromium browser
pkill -9 -f chromium

# Wait for processes to terminate
sleep 1

# Verify camera is released
if lsof /dev/video0 2>/dev/null; then
    echo "⚠️  Warning: Camera still in use, forcing release..."
    fuser -k /dev/video0 2>/dev/null
fi

# Clean up log file
rm -f /tmp/smart_oral_backend.log

echo "✅ Smart Oral Station stopped"
