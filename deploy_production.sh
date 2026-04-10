#!/bin/bash

# Smart Oral Station - Production Deployment Script
# Run this script on the Raspberry Pi to deploy the application

echo "========================================"
echo "Smart Oral Station - Production Deploy"
echo "========================================"
echo ""

INSTALL_DIR="$HOME/smart_oral_station"
BACKEND_DIR="$INSTALL_DIR/backend"
FLUTTER_DIR="$INSTALL_DIR/flutter_app"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Check if running on Raspberry Pi
if [ ! -f /proc/device-tree/model ] || ! grep -q "Raspberry Pi" /proc/device-tree/model; then
    echo -e "${YELLOW}Warning: This doesn't appear to be a Raspberry Pi${NC}"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo "1. Installing system dependencies..."
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip
sudo apt-get install -y libopencv-dev python3-opencv
sudo apt-get install -y v4l-utils

echo -e "${GREEN}✓ System dependencies installed${NC}"
echo ""

echo "2. Setting up Python backend..."
cd "$BACKEND_DIR"

if [ ! -d "venv" ]; then
    python3 -m venv venv
fi

source venv/bin/activate
pip install -r requirements.txt

echo -e "${GREEN}✓ Backend setup complete${NC}"
echo ""

echo "3. Building Flutter application..."
cd "$FLUTTER_DIR"

flutter pub get
flutter build linux --release

echo -e "${GREEN}✓ Flutter build complete${NC}"
echo ""

echo "4. Setting up systemd service..."

# Create systemd service file
sudo tee /etc/systemd/system/smart-oral-backend.service > /dev/null <<EOF
[Unit]
Description=Smart Oral Station Backend
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$BACKEND_DIR
ExecStart=$BACKEND_DIR/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable smart-oral-backend
sudo systemctl start smart-oral-backend

echo -e "${GREEN}✓ Backend service installed${NC}"
echo ""

echo "5. Setting up Flutter autostart..."

mkdir -p ~/.config/autostart

cat > ~/.config/autostart/smart-oral-station.desktop <<EOF
[Desktop Entry]
Type=Application
Name=Smart Oral Station
Exec=$FLUTTER_DIR/build/linux/x64/release/bundle/smart_oral_station
X-GNOME-Autostart-enabled=true
EOF

echo -e "${GREEN}✓ Autostart configured${NC}"
echo ""

echo "6. Setting up GPIO permissions..."
sudo usermod -a -G gpio $USER

echo -e "${GREEN}✓ GPIO permissions set${NC}"
echo ""

echo "========================================"
echo -e "${GREEN}Deployment Complete!${NC}"
echo "========================================"
echo ""
echo "Backend status:"
sudo systemctl status smart-oral-backend --no-pager
echo ""
echo "To start the application now, run:"
echo "  $FLUTTER_DIR/build/linux/x64/release/bundle/smart_oral_station"
echo ""
echo "The application will auto-start on next boot."
echo ""
echo -e "${YELLOW}Note: You may need to log out and back in for GPIO permissions to take effect.${NC}"
