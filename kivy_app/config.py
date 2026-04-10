"""
Configuration constants for Smart Oral Station
"""

# Medical Theme Colors
COLORS = {
    'white': (1, 1, 1, 1),
    'light_blue': (0, 0.68, 0.94, 1),  # #00AEEF
    'soft_grey': (0.95, 0.95, 0.95, 1),
    'alert_red': (0.9, 0.2, 0.2, 1),
    'dark_grey': (0.3, 0.3, 0.3, 1),
    'success_green': (0.2, 0.8, 0.3, 1),
    'warning_yellow': (1, 0.8, 0, 1),
    'black': (0, 0, 0, 1),
    'transparent': (0, 0, 0, 0)
}

# WebSocket Configuration
WS_URL = 'ws://localhost:8000/ws'
WS_RECONNECT_INTERVAL = 5  # seconds

# Screen Configuration
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 480

# Font Sizes
FONT_SIZES = {
    'title': 32,
    'subtitle': 24,
    'body': 18,
    'button': 20,
    'small': 14
}

# Application Text (English)
THAI_TEXT = {
    'app_name': 'Smart Oral Station',
    'subtitle': 'Oral Cancer Screening System',
    'welcome': 'Welcome',
    'ready': 'System Ready',
    'not_ready': 'System Not Ready',
    'start_scan': 'Start Scan',
    'scanning': 'Scanning',
    'stop_scan': 'Stop Scan',
    'emergency_stop': 'Emergency Stop',
    'results': 'Scan Results',
    'done': 'Done',
    'back': 'Back',
    'camera_status': 'Camera Status',
    'motor_status': 'Motor Status',
    'ai_status': 'AI Status',
    'connected': 'Connected',
    'disconnected': 'Disconnected',
    'error': 'Error',
    'no_detection': 'No Abnormalities Detected',
    'detection_found': 'Abnormalities Detected',
    'score': 'Score',
    'position': 'Position'
}
