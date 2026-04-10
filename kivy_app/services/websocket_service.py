"""
WebSocket Service for Smart Oral Station
Handles communication with the backend server
"""

import json
import threading
from typing import Callable, Optional
import websocket
from kivy.logger import Logger
from kivy.clock import Clock
import base64

class WebSocketService:
    """WebSocket client service for backend communication"""
    
    def __init__(self):
        self.ws: Optional[websocket.WebSocketApp] = None
        self.url: str = ''
        self.is_connected: bool = False
        self.thread: Optional[threading.Thread] = None
        
        # Callbacks
        self.on_status_update: Optional[Callable] = None
        self.on_video_frame: Optional[Callable] = None
        self.on_ai_result: Optional[Callable] = None
        self.on_connection_change: Optional[Callable] = None
        
    def connect(self, url: str):
        """Connect to WebSocket server"""
        self.url = url
        
        self.ws = websocket.WebSocketApp(
            url,
            on_open=self._on_open,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close
        )
        
        # Run WebSocket in a separate thread
        self.thread = threading.Thread(target=self.ws.run_forever, daemon=True)
        self.thread.start()
        
        Logger.info(f"WebSocketService: Connecting to {url}")
    
    def disconnect(self):
        """Disconnect from WebSocket server"""
        if self.ws:
            self.ws.close()
            self.is_connected = False
            Logger.info("WebSocketService: Disconnected")
    
    def send_command(self, command: str, params: dict = None):
        """Send command to backend"""
        if not self.is_connected:
            Logger.warning("WebSocketService: Not connected, cannot send command")
            return
        
        message = {
            'command': command,
            'params': params or {}
        }
        
        try:
            self.ws.send(json.dumps(message))
            Logger.info(f"WebSocketService: Sent command: {command}")
        except Exception as e:
            Logger.error(f"WebSocketService: Failed to send command: {e}")
    
    def start_scan(self):
        """Start scanning process"""
        self.send_command('START_SCAN')
    
    def stop_scan(self):
        """Stop scanning process"""
        self.send_command('STOP_SCAN')
    
    def emergency_stop(self):
        """Emergency stop"""
        self.send_command('EMERGENCY_STOP')
    
    def get_status(self):
        """Request current status"""
        self.send_command('GET_STATUS')
    
    def _on_open(self, ws):
        """Called when connection is opened"""
        self.is_connected = True
        Logger.info("WebSocketService: Connection opened")
        
        if self.on_connection_change:
            Clock.schedule_once(lambda dt: self.on_connection_change(True), 0)
        
        # Request initial status
        self.get_status()
    
    def _on_message(self, ws, message):
        """Called when message is received"""
        try:
            data = json.loads(message)
            msg_type = data.get('type', '')
            
            if msg_type == 'status_update':
                self._handle_status_update(data.get('data', {}))
            elif msg_type == 'video_frame':
                self._handle_video_frame(data.get('data', {}))
            elif msg_type == 'ai_result':
                self._handle_ai_result(data.get('data', {}))
            elif msg_type == 'scan_complete':
                self._handle_scan_complete(data.get('data', {}))
            elif msg_type == 'error':
                self._handle_error(data.get('data', {}))
            
        except json.JSONDecodeError as e:
            Logger.error(f"WebSocketService: Failed to parse message: {e}")
    
    def _on_error(self, ws, error):
        """Called when error occurs"""
        Logger.error(f"WebSocketService: Error: {error}")
    
    def _on_close(self, ws, close_status_code, close_msg):
        """Called when connection is closed"""
        self.is_connected = False
        Logger.info(f"WebSocketService: Connection closed: {close_status_code} - {close_msg}")
        
        if self.on_connection_change:
            Clock.schedule_once(lambda dt: self.on_connection_change(False), 0)
    
    def _handle_status_update(self, data):
        """Handle status update message"""
        if self.on_status_update:
            Clock.schedule_once(lambda dt: self.on_status_update(data), 0)
    
    def _handle_video_frame(self, data):
        """Handle video frame message"""
        if self.on_video_frame:
            try:
                # Decode base64 frame
                frame_b64 = data.get('frame', '')
                if frame_b64:
                    frame_data = base64.b64decode(frame_b64)
                    Clock.schedule_once(lambda dt: self.on_video_frame(frame_data), 0)
            except Exception as e:
                Logger.error(f"WebSocketService: Failed to decode video frame: {e}")
    
    def _handle_ai_result(self, data):
        """Handle AI result message"""
        if self.on_ai_result:
            Clock.schedule_once(lambda dt: self.on_ai_result(data), 0)
    
    def _handle_scan_complete(self, data):
        """Handle scan complete message"""
        Logger.info(f"WebSocketService: Scan complete: {data}")
        # This will be handled by the scanning screen
    
    def _handle_error(self, data):
        """Handle error message"""
        error_msg = data.get('message', 'Unknown error')
        Logger.error(f"WebSocketService: Backend error: {error_msg}")
