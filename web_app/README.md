# Smart Oral Station - Web UI

Beautiful Material Design web interface for the Smart Oral Station touchscreen.

## Features

✨ **Beautiful Material Design** - Looks like Flutter with smooth animations  
🎨 **Professional Medical Theme** - Light Blue (#00AEEF) accent color  
📱 **Touch-Optimized** - Perfect for 7-inch touchscreen (800x480)  
🚀 **Real-time Updates** - WebSocket communication with backend  
📹 **Live Video Feed** - JPEG video streaming  
🤖 **AI Detection Display** - Real-time abnormality detection  
⚡ **Fast & Lightweight** - Pure HTML/CSS/JavaScript, no frameworks  

## Quick Start

### 1. Start Backend
```bash
cd /home/ferng/Project/smart_oral_station/backend
./start_backend.sh
```

### 2. Open Web UI
```bash
cd /home/ferng/Project/smart_oral_station
./start_web_ui.sh
```

The UI will open in fullscreen Chromium browser automatically!

## Manual Testing

Open in any browser:
```bash
# Using Python's built-in server
cd /home/ferng/Project/smart_oral_station/web_app
python3 -m http.server 8080
```

Then open: `http://localhost:8080`

## Architecture

```
web_app/
├── index.html          # Main HTML structure
├── styles.css          # Material Design styling
└── app.js              # WebSocket client & app logic
```

## Screens

### Welcome Screen
- System status indicators (Camera, Motor, AI)
- Overall readiness indicator
- Start Scan button (enabled when all systems ready)

### Scanning Screen
- Live video feed from camera
- Progress bar (0-100%)
- AI detection indicators
- Stop Scan and Emergency Stop buttons

### Result Screen
- Scan summary
- List of detections (if any)
- Detection details (position, score, class)
- Done button to return to welcome

## WebSocket Communication

### Commands Sent
- `START_SCAN` - Start scanning process
- `STOP_SCAN` - Stop scanning
- `EMERGENCY_STOP` - Emergency stop all hardware
- `GET_STATUS` - Request system status

### Messages Received
- `status_update` - System status updates
- `video_frame` - Video frames (base64 JPEG)
- `ai_result` - AI detection results
- `scan_complete` - Scan completion notification
- `error` - Error messages

## Customization

### Colors
Edit in `styles.css`:
- Primary: `#00AEEF` (Light Blue)
- Success: `#4CAF50` (Green)
- Warning: `#FFC107` (Yellow)
- Danger: `#E53935` (Red)

### Layout
Optimized for 800x480 touchscreen. To adjust:
```css
#app {
    width: 800px;
    height: 480px;
}
```

### Backend URL
Edit in `app.js`:
```javascript
const wsUrl = 'ws://localhost:8000/ws';
```

## Browser Compatibility

✅ Chromium/Chrome  
✅ Firefox  
✅ Edge  
✅ Safari  

## Production Deployment

### Fullscreen Kiosk Mode
The `start_web_ui.sh` script launches Chromium in kiosk mode:
- No address bar
- No navigation UI
- Fullscreen
- No error dialogs

### Auto-start on Boot
Add to `/etc/rc.local`:
```bash
/home/ferng/Project/smart_oral_station/backend/start_backend.sh &
sleep 3
/home/ferng/Project/smart_oral_station/start_web_ui.sh &
```

Or create systemd services for better control.

## Troubleshooting

### WebSocket connection fails
- Ensure backend is running on port 8000
- Check firewall settings
- Try `ws://127.0.0.1:8000/ws`

### No video display
- Check camera status on welcome screen
- Verify backend is sending frames
- Check browser console for errors

### UI not responsive
- Ensure display resolution is correct
- Check browser zoom level (should be 100%)
- Clear browser cache

## Development

### Live Reload
For development, use a local server:
```bash
cd web_app
python3 -m http.server 8080
```

### Debugging
Open browser console (F12) to see:
- WebSocket connection status
- Command/message logs
- JavaScript errors

## Comparison with Other Options

| Feature | Web UI | Kivy | Flutter |
|---------|--------|------|---------|
| UI Quality | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| ARM Support | ✅ Perfect | ✅ Good | ❌ Issues |
| Installation | ✅ Easy | ⚠️ Medium | ❌ Hard |
| Performance | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| Customization | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

## License

Part of Smart Oral Station project
