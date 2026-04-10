# Smart Oral Station - Architecture Documentation

## 📋 Project Overview

Smart Oral Station is a medical device application for automated oral cancer screening, running on a Raspberry Pi 5 with a 7-inch touchscreen. The system combines hardware control, real-time video streaming, and AI-powered lesion detection.

---

## 🏗️ System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Raspberry Pi 5                            │
│                                                               │
│  ┌──────────────────────┐      ┌──────────────────────┐    │
│  │  Flutter Frontend    │◄────►│  Python Backend      │    │
│  │  (Linux Desktop)     │ WS   │  (FastAPI)           │    │
│  │                      │      │                       │    │
│  │  - UI/UX Layer       │      │  - Hardware Control  │    │
│  │  - State Management  │      │  - Video Streaming   │    │
│  │  - Video Display     │      │  - AI Inference      │    │
│  └──────────────────────┘      └──────────────────────┘    │
│           ▲                              │                   │
│           │                              ▼                   │
│           │                    ┌──────────────────┐         │
│           │                    │   Hardware Layer │         │
│           │                    │                  │         │
│           │                    │  - GPIO Control  │         │
│           │                    │  - USB Camera    │         │
│           └────────────────────│  - Servos        │         │
│            Display             │  - Linear Act.   │         │
│                                └──────────────────┘         │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔄 Communication Flow

### WebSocket Communication

Flutter and Python communicate via WebSocket for real-time, bidirectional data exchange.

**Connection URL:** `ws://localhost:8000/ws`

#### Message Flow:

1. **Connection Establishment**
   ```
   Flutter → Backend: WebSocket Connect
   Backend → Flutter: connection_established + initial status
   ```

2. **Command Sending (Flutter → Backend)**
   ```json
   {
     "command": "START_SCAN",
     "params": {}
   }
   ```

3. **Data Streaming (Backend → Flutter)**
   ```json
   {
     "type": "video_frame",
     "data": {
       "frame": "base64_encoded_jpeg",
       "timestamp": "2026-01-14T10:30:00"
     }
   }
   ```

### Supported Commands

| Command | Parameters | Description |
|---------|-----------|-------------|
| `START_SCAN` | - | Initiate scanning process |
| `STOP_SCAN` | - | Stop scanning |
| `EMERGENCY_STOP` | - | Immediate halt of all operations |
| `MOVE_LINEAR` | `position: 0-100` | Move linear actuator |
| `SET_PAN_TILT` | `pan: 0-180, tilt: 0-180` | Control camera servos |
| `TOGGLE_UV` | `active: boolean` | Toggle UV sterilization |
| `ANALYZE_FRAME` | - | Trigger AI analysis |
| `GET_STATUS` | - | Request system status |

### Message Types (Backend → Flutter)

| Type | Description | Data Structure |
|------|-------------|----------------|
| `connection_established` | Initial connection | System status |
| `video_frame` | Video stream frame | Base64 JPEG + timestamp |
| `ai_result` | AI detection result | Detection + confidence + bbox |
| `hardware_update` | Hardware state change | Position/angle updates |
| `status_update` | System status | Full system state |
| `error` | Error message | Error description |

---

## 📱 Flutter Application Structure

### Directory Layout

```
flutter_app/
├── lib/
│   ├── main.dart                    # Application entry point
│   ├── models/                      # Data models
│   │   ├── system_status.dart       # Hardware status model
│   │   ├── ai_detection_result.dart # AI result model
│   │   └── scan_state.dart          # Scanning state enum
│   ├── providers/                   # State management
│   │   └── app_state_provider.dart  # Main app state (Provider)
│   ├── services/                    # Business logic
│   │   └── websocket_service.dart   # WebSocket communication
│   ├── screens/                     # UI screens
│   │   ├── welcome_screen.dart      # Home/standby screen
│   │   ├── scanning_screen.dart     # Main scanning UI
│   │   └── result_screen.dart       # Results display
│   ├── widgets/                     # Reusable components
│   └── utils/                       # Utilities
│       └── app_theme.dart           # Theme configuration
├── pubspec.yaml                     # Dependencies
└── assets/                          # Images, icons
```

### State Management (Provider Pattern)

**AppStateProvider** manages:
- Connection status
- System status (hardware state)
- Scanning state and progress
- Video frames (base64)
- AI detection results
- Error handling

**Key Benefits:**
- Centralized state
- Reactive UI updates
- Easy testing
- Separation of concerns

### Data Flow

```
User Action → Provider Method → WebSocket Service → Backend
                    ↓
                Update State
                    ↓
            Notify Listeners
                    ↓
            UI Rebuilds (Consumer widgets)
```

---

## 🐍 Python Backend Structure

### Core Components

1. **HardwareController**
   - Controls GPIO pins
   - Manages linear actuator (0-100% position)
   - Controls pan/tilt servos (0-180°)
   - UV sterilization control
   - Simulation mode for testing without hardware

2. **VideoStreamHandler**
   - USB camera capture (OpenCV)
   - Frame encoding (JPEG + Base64)
   - AI overlay rendering
   - Dummy stream for testing

3. **AIInferenceHandler**
   - Frame analysis
   - Lesion detection
   - Confidence scoring
   - Currently simulated (ready for real model integration)

4. **FastAPI Application**
   - REST endpoints for status checks
   - WebSocket endpoint for real-time communication
   - CORS enabled for development
   - Automatic reconnection handling

### Hardware Control Flow

```
WebSocket Command → Command Parser → Hardware Controller
                                            ↓
                                    GPIO/Servo Control
                                            ↓
                                    Status Update
                                            ↓
                                    Broadcast to Clients
```

### Video Streaming Pipeline

```
Camera Capture (30 FPS)
        ↓
AI Overlay (if detection exists)
        ↓
JPEG Encoding (quality: 80)
        ↓
Base64 Encoding
        ↓
WebSocket Send to All Clients
```

---

## 🎨 UI/UX Design

### Theme Colors

- **Primary Blue:** `#00AEEF` - Medical brand color
- **White:** `#FFFFFF` - Clean background
- **Soft Grey:** `#F5F5F5` - Secondary surfaces
- **Alert Red:** `#E53935` - Warnings/emergency
- **Success Green:** `#43A047` - Success states

### Screen Specifications

#### 1. Welcome/Standby Screen
- **Purpose:** System ready state and scan initiation
- **Key Elements:**
  - Connection status indicator
  - Smart Oral Station logo
  - System Ready indicator (green check)
  - UV Sterilization status
  - Large "START SCREENING" button
- **State Requirements:**
  - Connection must be active
  - System must be ready
  - UV can be active or inactive

#### 2. Scanning Screen
- **Purpose:** Real-time scanning with live video feed
- **Key Elements:**
  - Full-screen video display
  - AI detection overlay (red bounding box if detected)
  - Progress bar (0-100%)
  - Emergency STOP button (prominent, red)
  - Control buttons (capture, pause, complete)
- **Safety Features:**
  - Confirmation dialog before exit
  - Emergency stop always accessible
  - Clear visual feedback for all states

#### 3. Result Screen
- **Purpose:** Display scan results and recommendations
- **Key Elements:**
  - Captured image with AI overlay
  - Detection status (detected/clear)
  - Confidence percentage
  - Classification (if available)
  - Recommendations list
  - Save Report and Finish buttons
- **States:**
  - No detection: Green indicators, maintenance recommendations
  - Detection: Red/orange indicators, urgent action recommendations

---

## 🔧 Deployment Guide

### Prerequisites

**Raspberry Pi 5 Setup:**
- Raspberry Pi OS (64-bit recommended)
- 7-inch touchscreen connected
- USB intraoral camera connected
- Python 3.9+ installed
- Flutter 3.0+ installed for Linux

### Backend Deployment

```bash
# 1. Navigate to backend directory
cd ~/smart_oral_station/backend

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the server
python main.py

# Server will start on http://0.0.0.0:8000
```

**Auto-start on Boot (systemd service):**

Create `/etc/systemd/system/smart-oral-backend.service`:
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

Enable and start:
```bash
sudo systemctl enable smart-oral-backend
sudo systemctl start smart-oral-backend
```

### Flutter Deployment

```bash
# 1. Navigate to Flutter app directory
cd ~/smart_oral_station/flutter_app

# 2. Update dependencies
flutter pub get

# 3. Build for Linux
flutter build linux --release

# 4. Run the application
flutter run -d linux
```

**Configuration:**

In `lib/main.dart`, update the host for production:
```dart
AppStateProvider(
  host: 'localhost', // or Raspberry Pi IP if networked
  port: 8000,
)
```

**Auto-start Flutter App:**

Create desktop autostart entry:
```bash
mkdir -p ~/.config/autostart
nano ~/.config/autostart/smart-oral-station.desktop
```

Content:
```ini
[Desktop Entry]
Type=Application
Name=Smart Oral Station
Exec=/home/pi/smart_oral_station/flutter_app/build/linux/x64/release/bundle/smart_oral_station
X-GNOME-Autostart-enabled=true
```

---

## 🧪 Testing & Development

### Testing Without Hardware

Both backend and frontend support simulation mode:

**Backend:** Automatically detects missing GPIO and runs in simulation mode
- Dummy video stream with timestamp
- Simulated hardware movements
- Random AI detections for testing

**Flutter:** Connect to localhost backend
```dart
AppStateProvider(host: 'localhost', port: 8000)
```

### Development Tips

1. **Hot Reload:** Use `flutter run` for live UI updates
2. **Backend Logs:** Check console for WebSocket messages and commands
3. **State Debugging:** Use Provider DevTools extension
4. **Network Testing:** Use Chrome DevTools to inspect WebSocket traffic

---

## 🔒 Security Considerations

1. **Local Network Only:** Backend should not be exposed to internet
2. **No Authentication:** Current version assumes single-device, trusted environment
3. **Data Privacy:** No patient data is stored or transmitted (add encryption if needed)
4. **GPIO Permissions:** Ensure proper user permissions for GPIO access

---

## 🚀 Future Enhancements

### Planned Features

1. **Real AI Model Integration**
   - TensorFlow Lite or PyTorch Mobile
   - On-device inference for privacy
   - Model updates via secure channel

2. **Report Generation**
   - PDF export with images
   - Patient information forms
   - Secure storage

3. **Multi-language Support**
   - Thai language (primary)
   - English (secondary)

4. **Cloud Sync (Optional)**
   - Encrypted data backup
   - Remote monitoring dashboard
   - Analytics and trends

5. **Advanced Hardware Control**
   - Autofocus adjustment
   - Brightness control
   - Multiple camera support

---

## 📞 Support & Troubleshooting

### Common Issues

**1. WebSocket Connection Failed**
- Check backend is running: `sudo systemctl status smart-oral-backend`
- Verify firewall settings
- Check host/port configuration in Flutter app

**2. No Video Stream**
- Verify camera is connected: `ls /dev/video*`
- Check camera permissions
- Try different camera index in backend

**3. GPIO Errors**
- Ensure user is in `gpio` group: `sudo usermod -a -G gpio pi`
- Check GPIO pin configuration in `HardwareController`

**4. Flutter Build Errors**
- Run `flutter clean && flutter pub get`
- Check Flutter version: `flutter --version`
- Verify Linux dependencies are installed

### Debug Commands

```bash
# Check backend status
curl http://localhost:8000/api/status

# Test WebSocket connection
websocat ws://localhost:8000/ws

# Monitor backend logs
journalctl -u smart-oral-backend -f

# Check camera devices
v4l2-ctl --list-devices
```

---

## 📄 License & Credits

**Project:** Smart Oral Station  
**Purpose:** Medical Device - Oral Cancer Screening  
**Platform:** Raspberry Pi 5 + 7" Touchscreen  
**Framework:** Flutter (Frontend) + FastAPI (Backend)  

---

## 📊 Project Statistics

- **Backend:** ~600 lines of Python
- **Flutter App:** ~1500 lines of Dart
- **Total Files:** 15+
- **Dependencies:** 10+ packages
- **Screens:** 3 main screens
- **WebSocket Messages:** 8 command types, 6 response types

---

**End of Documentation**
