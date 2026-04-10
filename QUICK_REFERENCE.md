# Smart Oral Station - Quick Reference Card

## 🚀 Quick Commands

```bash
# Start Development Environment
cd ~/Project/smart_oral_station
./start_dev.sh

# Deploy to Production (Raspberry Pi)
./deploy_production.sh

# Manual Backend Start
cd backend
source venv/bin/activate
python main.py

# Manual Flutter Start
cd flutter_app
flutter run -d linux

# Check Backend Status
curl http://localhost:8000/
sudo systemctl status smart-oral-backend
```

---

## 📡 WebSocket Commands (Flutter → Backend)

| Command | Parameters | Purpose |
|---------|-----------|---------|
| `START_SCAN` | - | Begin scanning |
| `STOP_SCAN` | - | Stop scanning |
| `EMERGENCY_STOP` | - | Immediate halt |
| `MOVE_LINEAR` | `position: 0-100` | Move actuator |
| `SET_PAN_TILT` | `pan: 0-180, tilt: 0-180` | Camera angle |
| `TOGGLE_UV` | `active: boolean` | UV light |
| `ANALYZE_FRAME` | - | Run AI |
| `GET_STATUS` | - | Get state |

---

## 📨 Message Types (Backend → Flutter)

| Type | Data | Purpose |
|------|------|---------|
| `connection_established` | SystemStatus | Initial state |
| `video_frame` | base64 JPEG | Video stream |
| `ai_result` | Detection info | AI results |
| `hardware_update` | Position/angles | Hardware state |
| `status_update` | Full state | System status |
| `error` | Error message | Error info |

---

## 📂 Key Files

```
smart_oral_station/
├── backend/main.py              # Backend server (600 lines)
├── flutter_app/lib/
│   ├── main.dart                # App entry point
│   ├── providers/app_state_provider.dart  # State management
│   ├── services/websocket_service.dart    # Communication
│   └── screens/
│       ├── welcome_screen.dart   # Screen 1
│       ├── scanning_screen.dart  # Screen 2
│       └── result_screen.dart    # Screen 3
└── ARCHITECTURE.md              # Full documentation
```

---

## 🎨 Theme Colors

```dart
Primary Blue:   #00AEEF
White:          #FFFFFF
Soft Grey:      #F5F5F5
Alert Red:      #E53935
Success Green:  #43A047
```

---

## 🔧 Configuration Locations

| What | Where | Variable |
|------|-------|----------|
| Backend IP | `flutter_app/lib/main.dart` | `host:` |
| Backend Port | `flutter_app/lib/main.dart` | `port:` |
| Camera ID | `backend/main.py` | `camera_id` in `start_camera()` |
| GPIO Pins | `backend/main.py` | `_init_gpio()` method |
| Video Resolution | `backend/main.py` | `CAP_PROP_FRAME_WIDTH/HEIGHT` |

---

## 🐛 Troubleshooting

### Connection Failed
```bash
# Check backend
curl http://localhost:8000/

# Check port
netstat -tuln | grep 8000

# Restart backend
sudo systemctl restart smart-oral-backend
```

### Camera Issues
```bash
# List cameras
ls /dev/video*

# Test camera
ffplay /dev/video0
```

### GPIO Errors
```bash
# Add user to GPIO group
sudo usermod -a -G gpio $USER
```

---

## 📊 Project Stats

- **Total Files:** 20+
- **Code Lines:** 2,000+ (Dart + Python)
- **Documentation:** 4 guides, 2,000+ lines
- **Screens:** 3 complete UI screens
- **Commands:** 8 WebSocket commands
- **Message Types:** 6 response types
- **Dependencies:** 15 packages total

---

## ✅ Testing Checklist

- [ ] Backend starts successfully
- [ ] Flutter app connects (green indicator)
- [ ] Video stream displays smoothly
- [ ] "START SCREENING" button works
- [ ] Progress bar advances
- [ ] Results screen shows image
- [ ] Navigation works (all screens)
- [ ] Emergency stop functions

---

## 📱 Screen Navigation

```
Welcome Screen
    │
    ├─► [START SCREENING] ─► Scanning Screen
                                    │
                                    ├─► [Complete] ─► Result Screen
                                    │                      │
                                    │                      └─► [Finish] ─► Welcome Screen
                                    │
                                    └─► [STOP] ─► Welcome Screen
```

---

## 🔐 Security Notes

- 🔒 Local network only
- 🔒 No authentication (single device)
- 🔒 No cloud connection (privacy)
- 🔒 Add encryption if storing patient data

---

## 📞 Support Files

- `README.md` - Overview
- `GETTING_STARTED.md` - Beginner guide
- `ARCHITECTURE.md` - Technical docs
- `PROJECT_SUMMARY.md` - Complete summary
- `backend/README.md` - API docs

---

## 🎯 Quick Test

```bash
# 1. Start system
./start_dev.sh

# 2. Verify in browser
curl http://localhost:8000/api/status

# 3. Check Flutter console for:
#    "✅ WebSocket connected"

# 4. Click START SCREENING
#    Should show video feed

# Success! 🎉
```

---

**Print this card for quick reference during development!**
