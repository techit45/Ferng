# Smart Oral Station - Kivy Application

## Overview
This is the touchscreen UI application for the Smart Oral Station, built with **Kivy** for Python. It provides a native application experience optimized for the 7-inch Raspberry Pi touchscreen.

## Features
- ✅ **Native Application** - Full native app, not a web interface
- 🖐️ **Touch-Optimized** - Designed for touchscreen interaction
- 🎨 **Medical Theme** - Professional medical UI with Thai language support
- 📹 **Real-time Video** - Live camera feed during scanning
- 🤖 **AI Integration** - Real-time AI detection results
- 🔌 **WebSocket Communication** - Real-time bidirectional communication with backend

## Screens

### 1. Welcome Screen (`welcome_screen.py`)
- System status indicators (Camera, Motors, AI)
- Overall readiness status
- Start scan button (enabled when all systems ready)

### 2. Scanning Screen (`scanning_screen.py`)
- Live video feed from intraoral camera
- Real-time progress bar
- AI detection indicators
- Stop scan and emergency stop buttons

### 3. Result Screen (`result_screen.py`)
- Scan results summary
- List of AI detections (if any)
- Detection details (position, score, class)
- Done button to return to welcome screen

## Architecture

```
kivy_app/
├── main.py                          # Application entry point
├── config.py                        # Configuration constants
├── screens/
│   ├── __init__.py
│   ├── welcome_screen.py           # Welcome/Standby screen
│   ├── scanning_screen.py          # Scanning screen with video
│   └── result_screen.py            # Results display screen
└── services/
    ├── __init__.py
    └── websocket_service.py        # WebSocket client service
```

## Dependencies
- **Kivy 2.3.1+** - UI framework
- **websocket-client** - WebSocket communication
- **Pillow** - Image processing for video frames

## Running the Application

### Start Backend First
```bash
cd /home/ferng/Project/smart_oral_station
./start_backend.sh
```

### Start Kivy App
```bash
cd /home/ferng/Project/smart_oral_station
./start_kivy_app.sh
```

### Or Manually
```bash
cd /home/ferng/Project/smart_oral_station/kivy_app
source ../backend/venv/bin/activate
python3 main.py
```

## Configuration

### Window Size
Default: 800x480 (7-inch touchscreen)
Edit in `main.py`:
```python
Window.size = (800, 480)
Window.fullscreen = False  # Set to True for production
```

### Backend URL
Default: `ws://localhost:8000/ws`
Edit in `config.py`:
```python
WS_URL = 'ws://localhost:8000/ws'
```

### Colors
Medical theme colors in `config.py`:
- **White**: `#FFFFFF`
- **Light Blue**: `#00AEEF`
- **Soft Grey**: `#F2F2F2`
- **Alert Red**: `#E63333`
- **Success Green**: `#33CC66`

## WebSocket Communication

### Messages Sent to Backend
- `start_scan` - Start the scanning process
- `stop_scan` - Stop scanning normally
- `emergency_stop` - Emergency stop all hardware
- `get_status` - Request current system status

### Messages Received from Backend
- `status_update` - System status (camera, motors, AI, scan progress)
- `video_frame` - Video frame (base64 encoded JPEG)
- `ai_result` - AI detection results
- `scan_complete` - Scan finished notification
- `error` - Error messages

## Customization

### Thai Language Text
All Thai text is defined in `config.py` under `THAI_TEXT` dictionary. Easy to modify or add new text.

### Font Sizes
Font sizes are defined in `config.py` under `FONT_SIZES` dictionary:
- `title`: 32
- `subtitle`: 24
- `body`: 18
- `button`: 20
- `small`: 14

## Troubleshooting

### App doesn't start
- Ensure backend is running first
- Check virtual environment is activated
- Verify Kivy is installed: `pip list | grep -i kivy`

### No video display
- Check camera status in welcome screen
- Verify WebSocket connection (check terminal logs)
- Ensure backend is sending video frames

### WebSocket connection fails
- Verify backend is running on port 8000
- Check firewall settings
- Try connecting to `ws://127.0.0.1:8000/ws` instead

### Display issues on touchscreen
- Set `Window.fullscreen = True` in main.py
- Adjust `DISPLAY` environment variable if needed

## Development

### Adding New Screens
1. Create new screen file in `screens/`
2. Import in `main.py`
3. Add to screen manager in `build()` method

### Modifying UI
- Each screen has a `build_ui()` method
- Use Kivy widgets and layouts
- Follow medical theme colors from `config.py`

### Testing Without Hardware
The app works in development mode without actual hardware:
- Backend runs in simulation mode
- Mock video frames
- Simulated AI detections

## Production Deployment

### Full Screen Mode
Set in `main.py`:
```python
Window.fullscreen = True
```

### Auto-start on Boot
Add to `/etc/rc.local` or create systemd service:
```bash
/home/ferng/Project/smart_oral_station/start_backend.sh &
sleep 5
/home/ferng/Project/smart_oral_station/start_kivy_app.sh &
```

## Performance Notes
- Optimized for Raspberry Pi 5
- Video frames are JPEG compressed by backend
- UI updates run on main thread via `Clock.schedule_once()`
- WebSocket runs in separate daemon thread

## License
Part of Smart Oral Station project
