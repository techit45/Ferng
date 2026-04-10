# Smart Oral Station - Python Backend

## Overview
FastAPI-based backend for controlling hardware (GPIO, servos, linear actuator) and streaming video from the intraoral camera.

## Installation

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # On Linux/Mac
pip install -r requirements.txt
```

## Running the Server

```bash
python main.py
```

The server will start on `http://0.0.0.0:8000`

## API Endpoints

### REST API
- `GET /` - Health check
- `GET /api/status` - Get system status
- `POST /api/hardware/home` - Return to home position

### WebSocket
- `WS /ws` - Main WebSocket endpoint for real-time communication

## WebSocket Commands

Send JSON messages with this structure:
```json
{
  "command": "COMMAND_NAME",
  "params": {}
}
```

### Available Commands:
- `START_SCAN` - Start scanning process
- `STOP_SCAN` - Stop scanning
- `EMERGENCY_STOP` - Emergency stop
- `MOVE_LINEAR` - Move linear actuator (params: {"position": 0-100})
- `SET_PAN_TILT` - Control servos (params: {"pan": 0-180, "tilt": 0-180})
- `TOGGLE_UV` - Toggle UV sterilization (params: {"active": true/false})
- `ANALYZE_FRAME` - Run AI analysis on current frame
- `GET_STATUS` - Get current system status

## WebSocket Message Types (Server → Client)

- `video_frame` - Video frame data (base64 encoded JPEG)
- `ai_result` - AI detection results
- `hardware_update` - Hardware status update
- `status_update` - System status
- `error` - Error messages

## Hardware Simulation

When running without actual hardware (RPi.GPIO not available), the system runs in simulation mode with dummy outputs.
