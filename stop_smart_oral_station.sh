#!/bin/bash

# Smart Oral Station Stopper
# Stops both Backend and Frontend

echo "🛑 Stopping Smart Oral Station..."

# Get script directory
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# Stop the system
./stop_web_ui.sh

echo "✅ Smart Oral Station stopped!"
echo ""
echo "Press Enter to close..."
read
