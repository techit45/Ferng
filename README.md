# Smart Oral Station

🏥 **Automated Oral Cancer Screening System**

A medical device application running on Raspberry Pi 5 with Flutter UI and Python backend for automated oral cancer screening with AI-powered lesion detection.

---

## 🎯 Features

- ✨ **Modern Medical UI** - Clean, intuitive interface optimized for 7" touchscreen
- 🎥 **Real-time Video Streaming** - Live feed from intraoral USB camera
- 🤖 **AI-Powered Detection** - Automated oral lesion detection with confidence scoring
- 🔧 **Hardware Control** - Linear actuator and servo control via GPIO
- 🛡️ **Safety Features** - Emergency stop, UV sterilization indicator
- 📊 **Comprehensive Reports** - Detailed scan results with recommendations
- 🔄 **WebSocket Communication** - Real-time bidirectional data exchange

---

## 📁 Project Structure

```
smart_oral_station/
├── backend/                  # Python FastAPI backend
│   ├── main.py              # Main server application
│   ├── requirements.txt     # Python dependencies
│   └── README.md            # Backend documentation
├── flutter_app/             # Flutter frontend
│   ├── lib/
│   │   ├── main.dart        # App entry point
│   │   ├── models/          # Data models
│   │   ├── providers/       # State management
│   │   ├── services/        # WebSocket service
│   │   ├── screens/         # UI screens
│   │   ├── widgets/         # Reusable components
│   │   └── utils/           # Theme & utilities
│   ├── pubspec.yaml         # Flutter dependencies
│   └── assets/              # Images and resources
└── ARCHITECTURE.md          # Detailed architecture documentation
```

---

## 🚀 Quick Start

### Prerequisites

- Raspberry Pi 5 (or any Linux system for development)
- Python 3.9+
- Flutter 3.0+
- USB Camera (optional for testing, uses dummy stream)

### Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the server
python main.py
```

Server will start at `http://0.0.0.0:8000`

### Flutter App Setup

```bash
cd flutter_app

# Install dependencies
flutter pub get

# Run the app (Linux)
flutter run -d linux

# Or build for release
flutter build linux --release
```

---

## 🏗️ Architecture

### System Overview

```
┌─────────────────┐        WebSocket        ┌─────────────────┐
│  Flutter UI     │◄─────────────────────►│  Python Backend │
│  (Frontend)     │   Real-time Data       │  (FastAPI)      │
└─────────────────┘                        └─────────────────┘
        │                                           │
        │ Display                                   │ Control
        ▼                                           ▼
┌─────────────────┐                        ┌─────────────────┐
│  7" Touchscreen │                        │ Hardware Layer  │
│                 │                        │ - GPIO          │
│                 │                        │ - USB Camera    │
│                 │                        │ - Servos        │
└─────────────────┘                        └─────────────────┘
```

### Communication Protocol

**WebSocket URL:** `ws://localhost:8000/ws`

**Commands (Flutter → Backend):**
- `START_SCAN` - Begin scanning process
- `STOP_SCAN` - Stop scanning
- `EMERGENCY_STOP` - Immediate halt
- `MOVE_LINEAR` - Control actuator position
- `SET_PAN_TILT` - Control camera angle
- `TOGGLE_UV` - UV sterilization control
- `ANALYZE_FRAME` - Trigger AI analysis

**Messages (Backend → Flutter):**
- `video_frame` - Base64 encoded JPEG frames (~30 FPS)
- `ai_result` - Detection results with confidence
- `hardware_update` - System status updates
- `status_update` - Full system state

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed documentation.

---

## 🎨 User Interface

### Screen 1: Welcome/Standby
- System status indicators
- Connection status
- UV sterilization indicator
- Large "START SCREENING" button

### Screen 2: Scanning
- Full-screen video feed
- AI detection overlay (bounding boxes)
- Progress bar
- Emergency STOP button
- Control buttons (capture, pause)

### Screen 3: Results
- Captured image
- Detection status (detected/clear)
- Confidence level
- Recommendations
- Save and finish actions

---

## 🔧 Configuration

### Backend Configuration

Edit `backend/main.py` to configure:
- Camera device index (default: 0)
- GPIO pin assignments
- Video resolution (default: 1280x720)
- Frame rate (default: 30 FPS)

### Frontend Configuration

Edit `flutter_app/lib/main.dart` to configure:
```dart
AppStateProvider(
  host: 'localhost',  // Change to Pi IP for production
  port: 8000,
)
```

---

## 🧪 Development & Testing

### Testing Without Hardware

Both backend and frontend support **simulation mode**:

**Backend:**
- Automatically detects missing GPIO
- Generates dummy video stream
- Simulates hardware movements
- Random AI detections for testing

**Frontend:**
- Connects to localhost backend
- Full UI functionality
- Test all user flows

### Hot Reload Development

```bash
# Terminal 1: Run backend
cd backend && python main.py

# Terminal 2: Run Flutter with hot reload
cd flutter_app && flutter run -d linux
```

---

## 📦 Dependencies

### Python Backend
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `opencv-python` - Video capture
- `numpy` - Array operations
- `RPi.GPIO` - Raspberry Pi GPIO control

### Flutter Frontend
- `provider` - State management
- `web_socket_channel` - WebSocket client
- `intl` - Date formatting
- `http` - HTTP client

---

## 🚀 Deployment (Raspberry Pi)

### 1. Backend Auto-start

Create systemd service:

```bash
sudo nano /etc/systemd/system/smart-oral-backend.service
```

```ini
[Unit]
Description=Smart Oral Station Backend
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/smart_oral_station/backend
ExecStart=/home/pi/smart_oral_station/backend/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable smart-oral-backend
sudo systemctl start smart-oral-backend
```

### 2. Flutter Auto-start

Create desktop autostart:

```bash
mkdir -p ~/.config/autostart
nano ~/.config/autostart/smart-oral-station.desktop
```

```ini
[Desktop Entry]
Type=Application
Name=Smart Oral Station
Exec=/home/pi/smart_oral_station/flutter_app/build/linux/x64/release/bundle/smart_oral_station
X-GNOME-Autostart-enabled=true
```

---

## 🛠️ Troubleshooting

### Connection Issues
```bash
# Check backend status
curl http://localhost:8000/api/status

# View backend logs
journalctl -u smart-oral-backend -f
```

### Camera Issues
```bash
# List available cameras
ls /dev/video*

# Test camera
ffplay /dev/video0
```

### GPIO Permissions
```bash
# Add user to GPIO group
sudo usermod -a -G gpio $USER
```

---

## 📊 Project Status

- ✅ Backend API with WebSocket
- ✅ Hardware control (simulated)
- ✅ Video streaming
- ✅ Flutter UI (3 screens)
- ✅ State management (Provider)
- ✅ Real-time communication
- ⏳ AI model integration (simulated, ready for real model)
- ⏳ Report export (PDF)
- ⏳ Multi-language support

---

## 🔐 Security Notes

- System designed for **local use only**
- No authentication (single-device, trusted environment)
- No cloud connectivity (privacy-focused)
- Add encryption if transmitting patient data

---

## 📝 License

This project is for educational and medical research purposes.

---

## 👨‍💻 Development

**Tech Stack:**
- **Frontend:** Flutter 3.0+ (Dart)
- **Backend:** Python 3.9+ (FastAPI)
- **Platform:** Raspberry Pi 5 / Linux
- **Communication:** WebSocket (real-time)
- **State Management:** Provider pattern
- **Hardware:** GPIO, USB Camera, Servos

---

## 📞 Support

For issues and questions, please refer to:
- [ARCHITECTURE.md](ARCHITECTURE.md) - Detailed technical documentation
- [backend/README.md](backend/README.md) - Backend API documentation

---

**Built with ❤️ for better oral health screening**
