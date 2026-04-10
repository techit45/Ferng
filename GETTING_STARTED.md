# Getting Started with Smart Oral Station

Welcome! This guide will help you get the Smart Oral Station up and running.

---

## 📋 Prerequisites Checklist

Before you begin, ensure you have:

### Hardware
- [ ] Raspberry Pi 5 (or Linux computer for development)
- [ ] 7-inch touchscreen display
- [ ] USB intraoral camera (optional for testing)
- [ ] Linear actuator connected to GPIO (optional)
- [ ] 2x Servo motors for pan/tilt (optional)
- [ ] Power supply

### Software
- [ ] Raspberry Pi OS (64-bit) or Ubuntu
- [ ] Python 3.9 or higher
- [ ] Flutter 3.0 or higher
- [ ] Git (for version control)

---

## 🚀 Quick Start (5 Minutes)

### Step 1: Verify Installation

Open a terminal and check:

```bash
# Check Python
python3 --version
# Should show: Python 3.9.x or higher

# Check Flutter
flutter --version
# Should show: Flutter 3.x.x

# Check project structure
cd ~/Project/smart_oral_station
ls
# Should show: backend/ flutter_app/ README.md ...
```

### Step 2: Start Development Mode

The easiest way to get started:

```bash
cd ~/Project/smart_oral_station
./start_dev.sh
```

This script will:
1. ✅ Check all prerequisites
2. ✅ Set up Python virtual environment
3. ✅ Install all dependencies
4. ✅ Start the backend server
5. ✅ Launch the Flutter app

### Step 3: Test the Application

Once the app opens:

1. **Check Connection Status** (top-left corner)
   - Should show green "Connected" indicator

2. **Verify System Status**
   - "System Ready" should have a green checkmark
   - UV Sterilization shows current state

3. **Click "START SCREENING"**
   - App will navigate to scanning screen
   - Video feed will appear (dummy feed if no camera)

4. **Observe Video Stream**
   - Live video frames update (~30 FPS)
   - Timestamp updates in real-time

5. **Test Controls**
   - Click "Capture" to trigger AI analysis
   - Watch progress bar advance
   - When complete, view results screen

---

## 🔧 Manual Setup (Alternative)

If you prefer manual setup:

### Backend Setup

```bash
# Navigate to backend
cd ~/Project/smart_oral_station/backend

# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the server
python main.py
```

Keep this terminal open. Backend runs on `http://localhost:8000`

### Flutter Setup (New Terminal)

```bash
# Navigate to Flutter app
cd ~/Project/smart_oral_station/flutter_app

# Get dependencies
flutter pub get

# Run the app
flutter run -d linux
```

---

## 🎯 First Test Scenarios

### Scenario 1: Basic Connection Test

1. Start backend first
2. Wait 3 seconds
3. Start Flutter app
4. Verify "Connected" status
5. Check console logs for WebSocket messages

**Expected Output (Backend Console):**
```
✅ WebSocket client connected. Total connections: 1
📨 Received command: GET_STATUS
```

**Expected Output (Flutter Console):**
```
🔌 Connecting to WebSocket at ws://localhost:8000/ws
✅ WebSocket connected
📨 Received message type: connection_established
```

### Scenario 2: Video Stream Test

1. Ensure backend and Flutter are running
2. Click "START SCREENING" button
3. Observe video feed on scanning screen
4. Check FPS counter (should be ~30 FPS)

**What to Look For:**
- Smooth video playback
- Timestamp updates
- No lag or freezing

### Scenario 3: Hardware Simulation Test

1. On scanning screen, click "Capture"
2. Backend simulates AI analysis
3. Watch for detection overlay (appears randomly)
4. Check progress bar advances smoothly

---

## 🐛 Troubleshooting

### Problem: "WebSocket not connected"

**Solution:**
```bash
# Check if backend is running
curl http://localhost:8000/
# Should return JSON response

# Check port availability
netstat -tuln | grep 8000
# Should show LISTEN on port 8000
```

### Problem: "Camera not found"

**Solution:**
```bash
# List available cameras
ls /dev/video*

# If no camera, app will use dummy stream (this is fine for testing)
```

### Problem: Backend crashes on GPIO access

**Solution:**
```bash
# Add user to gpio group
sudo usermod -a -G gpio $USER

# Log out and back in, or use:
newgrp gpio
```

### Problem: Flutter build errors

**Solution:**
```bash
cd flutter_app

# Clean and rebuild
flutter clean
flutter pub get
flutter run -d linux
```

---

## 📱 Using the Application

### Welcome Screen

**Purpose:** System initialization and status check

**Actions:**
- View connection status (top-left)
- Check system readiness
- Monitor UV sterilization
- Start screening when ready

**Tips:**
- Wait for green "Connected" before starting
- Ensure "System Ready" is checked

### Scanning Screen

**Purpose:** Live scanning with real-time video

**Controls:**
- **STOP (Red):** Emergency stop - halts everything
- **Capture:** Trigger AI analysis on current frame
- **Pause:** Temporarily stop scanning
- **Complete:** Finish and view results

**Safety:**
- Emergency stop is always accessible
- Confirmation required to exit during scan

### Result Screen

**Purpose:** View and review scan results

**Information Shown:**
- Captured image with AI overlay
- Detection status (clear or detected)
- Confidence percentage
- Recommendations

**Actions:**
- **Save Report:** Export results (coming soon)
- **Finish:** Return to home screen

---

## 🎨 Customization

### Change Backend IP (for networked setup)

Edit `flutter_app/lib/main.dart`:

```dart
AppStateProvider(
  host: '192.168.1.100',  // Your Raspberry Pi IP
  port: 8000,
)
```

### Change Video Resolution

Edit `backend/main.py`:

```python
self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)   # 1080p
self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
```

### Customize Theme Colors

Edit `flutter_app/lib/utils/app_theme.dart`:

```dart
static const Color primaryBlue = Color(0xFF00AEEF);  // Change this
```

---

## 📚 Next Steps

### For Development
1. Read [ARCHITECTURE.md](ARCHITECTURE.md) for technical details
2. Explore the codebase structure
3. Add your own features
4. Integrate real AI model

### For Production
1. Connect actual hardware (camera, servos, actuator)
2. Configure GPIO pins in `backend/main.py`
3. Run `./deploy_production.sh` for auto-start setup
4. Test thoroughly before medical use

### For AI Integration
1. Replace `AIInferenceHandler` with real model
2. Use TensorFlow Lite or PyTorch Mobile
3. Optimize for Raspberry Pi performance
4. Validate detection accuracy

---

## ✅ Success Criteria

You know everything is working when:

- [x] Backend starts without errors
- [x] Flutter app connects successfully
- [x] Video stream displays smoothly
- [x] Progress bar advances during scan
- [x] Results screen shows captured image
- [x] All screens navigate properly

---

## 🆘 Getting Help

### Check Logs

**Backend Logs:**
```bash
# If running manually
# Check terminal output

# If running as service
sudo journalctl -u smart-oral-backend -f
```

**Flutter Logs:**
```bash
# Check terminal output during flutter run
```

### Common Commands

```bash
# Restart backend service
sudo systemctl restart smart-oral-backend

# Check backend status
sudo systemctl status smart-oral-backend

# View active connections
ss -tuln | grep 8000

# Test WebSocket
websocat ws://localhost:8000/ws
```

---

## 🎉 You're Ready!

Congratulations! You now have:
- ✅ A working Smart Oral Station setup
- ✅ Backend API serving video and handling hardware
- ✅ Flutter UI with 3 functional screens
- ✅ Real-time WebSocket communication
- ✅ Simulation mode for testing without hardware

**Next:** Try the test scenarios above, then customize for your needs!

---

**Need more help?** Check:
- [README.md](README.md) - Project overview
- [ARCHITECTURE.md](ARCHITECTURE.md) - Technical deep dive
- [backend/README.md](backend/README.md) - API documentation

**Happy coding! 🚀**
