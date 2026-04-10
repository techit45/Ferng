# Smart Oral Station - Visual Architecture Diagrams

## System Architecture Overview

```
┌────────────────────────────────────────────────────────────────────┐
│                         RASPBERRY PI 5                              │
│                                                                     │
│  ┌──────────────────────┐              ┌──────────────────────┐   │
│  │                      │              │                      │   │
│  │   FLUTTER FRONTEND   │◄───WebSocket──►│  PYTHON BACKEND     │   │
│  │   (Linux Desktop)    │              │  (FastAPI Server)    │   │
│  │                      │              │                      │   │
│  │  ┌────────────────┐  │              │  ┌────────────────┐ │   │
│  │  │ UI Layer       │  │              │  │ Hardware Ctrl  │ │   │
│  │  │ - 3 Screens    │  │              │  │ - GPIO         │ │   │
│  │  │ - Theme        │  │              │  │ - Servos       │ │   │
│  │  └────────────────┘  │              │  │ - Actuator     │ │   │
│  │                      │              │  └────────────────┘ │   │
│  │  ┌────────────────┐  │              │                      │   │
│  │  │ State Mgmt     │  │              │  ┌────────────────┐ │   │
│  │  │ - Provider     │  │              │  │ Video Stream   │ │   │
│  │  │ - Models       │  │              │  │ - OpenCV       │ │   │
│  │  └────────────────┘  │              │  │ - JPEG Encode  │ │   │
│  │                      │              │  └────────────────┘ │   │
│  │  ┌────────────────┐  │              │                      │   │
│  │  │ WebSocket      │  │              │  ┌────────────────┐ │   │
│  │  │ Service        │  │              │  │ AI Inference   │ │   │
│  │  └────────────────┘  │              │  │ - Detection    │ │   │
│  │                      │              │  │ - Analysis     │ │   │
│  └──────────────────────┘              │  └────────────────┘ │   │
│           │                             └──────────────────────┘   │
│           │                                      │                 │
│           ▼                                      ▼                 │
│  ┌──────────────────────┐              ┌──────────────────────┐   │
│  │ 7" TOUCHSCREEN       │              │ HARDWARE             │   │
│  │ Display              │              │ - USB Camera         │   │
│  └──────────────────────┘              │ - Linear Actuator    │   │
│                                        │ - Pan/Tilt Servos    │   │
│                                        │ - UV Light           │   │
│                                        └──────────────────────┘   │
└────────────────────────────────────────────────────────────────────┘
```

---

## Data Flow Diagram

```
┌─────────────┐
│    USER     │
└──────┬──────┘
       │ Touch/Click
       ▼
┌─────────────────────────────────────────┐
│          FLUTTER UI LAYER               │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │  Welcome → Scanning → Result    │   │
│  └─────────────────────────────────┘   │
└──────────┬──────────────────────────────┘
           │ User Action
           ▼
┌─────────────────────────────────────────┐
│       APP STATE PROVIDER                │
│  (Manages Application State)            │
│                                         │
│  • Connection Status                    │
│  • System Status                        │
│  • Scan State                           │
│  • Video Frame                          │
│  • AI Results                           │
└──────────┬──────────────────────────────┘
           │ Commands
           ▼
┌─────────────────────────────────────────┐
│      WEBSOCKET SERVICE                  │
│  (Real-time Communication)              │
│                                         │
│  Commands →  START_SCAN                 │
│              STOP_SCAN                  │
│              EMERGENCY_STOP             │
│              ANALYZE_FRAME              │
│                                         │
│  Messages ←  video_frame                │
│              ai_result                  │
│              status_update              │
└──────────┬──────────────────────────────┘
           │ WebSocket (ws://localhost:8000/ws)
           ▼
┌─────────────────────────────────────────┐
│         FASTAPI BACKEND                 │
│                                         │
│  ┌───────────────────────────────────┐ │
│  │  WebSocket Endpoint Handler       │ │
│  │  • Receive commands               │ │
│  │  • Process requests               │ │
│  │  • Broadcast responses            │ │
│  └───────────────────────────────────┘ │
└─────┬─────────┬─────────┬───────────────┘
      │         │         │
      ▼         ▼         ▼
┌──────────┐ ┌──────────┐ ┌──────────────┐
│Hardware  │ │ Video    │ │ AI           │
│Controller│ │ Stream   │ │ Inference    │
│          │ │ Handler  │ │ Handler      │
│ • GPIO   │ │ • Camera │ │ • Detection  │
│ • Servos │ │ • Encode │ │ • Analysis   │
│ • UV     │ │ • Stream │ │ • Results    │
└──────────┘ └──────────┘ └──────────────┘
     │            │              │
     ▼            ▼              ▼
┌────────────────────────────────────────┐
│         PHYSICAL HARDWARE              │
│  GPIO Pins | USB Camera | Actuator    │
└────────────────────────────────────────┘
```

---

## State Management Flow (Provider Pattern)

```
┌────────────────────────────────────────────────────┐
│               AppStateProvider                      │
│  (ChangeNotifier - notifies UI of state changes)   │
│                                                     │
│  State:                                             │
│  • isConnected: bool                               │
│  • systemStatus: SystemStatus                      │
│  • scanState: ScanState                            │
│  • currentVideoFrame: String?                      │
│  • lastAIResult: AIDetectionResult?                │
│  • scanProgress: double                            │
│                                                     │
│  Methods:                                           │
│  • connect()                                        │
│  • startScan()                                      │
│  • stopScan()                                       │
│  • emergencyStop()                                  │
│  • analyzeFrame()                                   │
│                                                     │
│  Stream Listeners:                                  │
│  • systemStatusStream → updates systemStatus        │
│  • videoFrameStream → updates currentVideoFrame     │
│  • aiResultStream → updates lastAIResult            │
│  • connectionStream → updates isConnected           │
│                                                     │
└─────────────────┬──────────────────────────────────┘
                  │
                  │ notifyListeners()
                  ▼
┌────────────────────────────────────────────────────┐
│                Consumer<AppStateProvider>           │
│  (Widgets that listen to state changes)            │
│                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────┐ │
│  │ Welcome      │  │ Scanning     │  │ Result   │ │
│  │ Screen       │  │ Screen       │  │ Screen   │ │
│  │              │  │              │  │          │ │
│  │ Rebuilds on  │  │ Rebuilds on  │  │ Rebuilds │ │
│  │ state change │  │ state change │  │ on state │ │
│  └──────────────┘  └──────────────┘  └──────────┘ │
└────────────────────────────────────────────────────┘
```

---

## Video Streaming Pipeline

```
┌──────────────┐
│  USB Camera  │
└──────┬───────┘
       │ 30 FPS
       ▼
┌──────────────────────┐
│  OpenCV Capture      │
│  cv2.VideoCapture()  │
└──────┬───────────────┘
       │ Raw Frame (numpy array)
       ▼
┌──────────────────────┐
│  AI Overlay (if any) │
│  Draw bounding box   │
└──────┬───────────────┘
       │ Frame with overlay
       ▼
┌──────────────────────┐
│  JPEG Encoding       │
│  cv2.imencode()      │
│  Quality: 80         │
└──────┬───────────────┘
       │ JPEG bytes
       ▼
┌──────────────────────┐
│  Base64 Encoding     │
│  base64.b64encode()  │
└──────┬───────────────┘
       │ Base64 string
       ▼
┌──────────────────────┐
│  WebSocket Send      │
│  {"type": "video_    │
│   frame", "data": …} │
└──────┬───────────────┘
       │ Over network
       ▼
┌──────────────────────┐
│  Flutter Receives    │
│  via Stream          │
└──────┬───────────────┘
       │ Decode base64
       ▼
┌──────────────────────┐
│  Image.memory()      │
│  Display on screen   │
└──────────────────────┘
```

---

## Scanning Workflow

```
┌─────────────┐
│   IDLE      │  ← Initial State
└──────┬──────┘
       │ User clicks "START SCREENING"
       ▼
┌─────────────┐
│ PREPARING   │  • Send START_SCAN command
└──────┬──────┘  • Move actuator to position
       │
       ▼
┌─────────────┐
│  SCANNING   │  • Stream video (30 FPS)
└──────┬──────┘  • Update progress bar
       │          • Trigger AI analysis
       │
       ├─────────────────┐
       │                 │
       ▼                 ▼
  [Normal Path]    [Emergency Stop]
       │                 │
       ▼                 ▼
┌─────────────┐   ┌──────────────────┐
│ ANALYZING   │   │ EMERGENCY_STOPPED│
└──────┬──────┘   └────────┬─────────┘
       │                   │
       ▼                   │
┌─────────────┐            │
│ COMPLETED   │            │
└──────┬──────┘            │
       │                   │
       ▼                   ▼
┌─────────────────────────────┐
│  Show Result Screen         │
└─────────────────────────────┘
       │
       │ User clicks "Finish"
       ▼
┌─────────────┐
│   IDLE      │  ← Back to initial
└─────────────┘
```

---

## Screen Transition Diagram

```
                    App Start
                        │
                        ▼
        ┌───────────────────────────────┐
        │      Welcome Screen           │
        │  • Connection Status          │
        │  • System Ready Indicator     │
        │  • UV Status                  │
        │  • [START SCREENING] Button   │
        └───────────────┬───────────────┘
                        │ Press START
                        ▼
        ┌───────────────────────────────┐
        │      Scanning Screen          │
        │  • Live Video Feed            │
        │  • AI Detection Overlay       │
        │  • Progress Bar               │
        │  • [EMERGENCY STOP] Button    │
        │  • [Capture] [Pause]          │
        └───────┬───────────────────────┘
                │ Scan Complete
                ▼
        ┌───────────────────────────────┐
        │      Result Screen            │
        │  • Captured Image             │
        │  • Detection Results          │
        │  • Confidence Score           │
        │  • Recommendations            │
        │  • [Save] [Finish] Buttons    │
        └───────────────┬───────────────┘
                        │ Press Finish
                        ▼
        ┌───────────────────────────────┐
        │      Welcome Screen           │
        │  (Back to start)              │
        └───────────────────────────────┘
```

---

## WebSocket Message Exchange

```
Flutter Client                    Python Backend
     │                                  │
     │───── WebSocket Connect ─────────>│
     │                                  │
     │<──── connection_established ─────│
     │      (initial system status)     │
     │                                  │
     │                                  │
     │─── {"command": "START_SCAN"} ───>│
     │                                  │
     │<──── {"type": "scan_started"} ───│
     │                                  │
     │<──── {"type": "video_frame"} ────│ (continuous)
     │<──── {"type": "video_frame"} ────│
     │<──── {"type": "video_frame"} ────│
     │                                  │
     │                                  │
     │── {"command": "ANALYZE_FRAME"} ─>│
     │                                  │
     │                                  │ [AI Processing]
     │                                  │
     │<──── {"type": "ai_result"} ──────│
     │      (detection + confidence)    │
     │                                  │
     │                                  │
     │─── {"command": "STOP_SCAN"} ────>│
     │                                  │
     │<──── {"type": "scan_stopped"} ───│
     │                                  │
```

---

## Component Dependencies

```
main.dart
    │
    ├─► AppStateProvider (Provider)
    │       │
    │       ├─► WebSocketService
    │       │       │
    │       │       └─► Models (SystemStatus, AIResult)
    │       │
    │       └─► Models (ScanState)
    │
    ├─► AppTheme
    │
    └─► Screens
            │
            ├─► WelcomeScreen
            │       └─► Consumer<AppStateProvider>
            │
            ├─► ScanningScreen
            │       └─► Consumer<AppStateProvider>
            │
            └─► ResultScreen
                    └─► Consumer<AppStateProvider>
```

---

## Hardware Control Flow

```
User Action (Flutter)
        │
        ▼
Command via WebSocket
        │
        ▼
Backend Command Parser
        │
        ├─► MOVE_LINEAR(50) ─────► HardwareController
        │                                 │
        │                                 ├─► GPIO.PWM()
        │                                 │   [Linear Actuator]
        │                                 │
        │                                 └─► Update Position
        │
        ├─► SET_PAN_TILT(90,45) ──► HardwareController
        │                                 │
        │                                 ├─► Servo.angle(pan)
        │                                 ├─► Servo.angle(tilt)
        │                                 │
        │                                 └─► Update Angles
        │
        └─► TOGGLE_UV(true) ───────► HardwareController
                                          │
                                          ├─► GPIO.output(HIGH)
                                          │   [UV Light]
                                          │
                                          └─► Update UV Status
                                                  │
                                                  ▼
                                    Broadcast Status Update
                                                  │
                                                  ▼
                                    All Connected Clients
                                    (Flutter receives update)
```

---

**These diagrams provide visual understanding of the system architecture!**
