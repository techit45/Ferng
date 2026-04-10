"""
Smart Oral Station - Kivy Application
Main entry point for the touchscreen UI
"""

import kivy
kivy.require('2.0.0')

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.logger import Logger

from screens.welcome_screen import WelcomeScreen
from screens.scanning_screen import ScanningScreen
from screens.result_screen import ResultScreen
from services.websocket_service import WebSocketService

# Set window size for 7-inch touchscreen (800x480)
Window.size = (800, 480)
Window.fullscreen = False  # Set to True for production

class SmartOralStationApp(App):
    """Main application class"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ws_service = None
        self.screen_manager = None
        
    def build(self):
        """Build the application UI"""
        Logger.info("SmartOralStation: Building application...")
        
        # Initialize WebSocket service
        self.ws_service = WebSocketService()
        
        # Create screen manager
        self.screen_manager = ScreenManager(transition=SlideTransition())
        
        # Add screens
        self.screen_manager.add_widget(WelcomeScreen(
            name='welcome',
            ws_service=self.ws_service
        ))
        self.screen_manager.add_widget(ScanningScreen(
            name='scanning',
            ws_service=self.ws_service
        ))
        self.screen_manager.add_widget(ResultScreen(
            name='result',
            ws_service=self.ws_service
        ))
        
        # Start with welcome screen
        self.screen_manager.current = 'welcome'
        
        # Connect to backend
        Clock.schedule_once(lambda dt: self.connect_backend(), 1)
        
        Logger.info("SmartOralStation: Application built successfully")
        return self.screen_manager
    
    def connect_backend(self):
        """Connect to the backend WebSocket server"""
        try:
            self.ws_service.connect('ws://localhost:8000/ws')
            Logger.info("SmartOralStation: Connected to backend")
        except Exception as e:
            Logger.error(f"SmartOralStation: Failed to connect to backend: {e}")
    
    def on_stop(self):
        """Called when the application is closing"""
        if self.ws_service:
            self.ws_service.disconnect()
        Logger.info("SmartOralStation: Application stopped")

if __name__ == '__main__':
    SmartOralStationApp().run()
