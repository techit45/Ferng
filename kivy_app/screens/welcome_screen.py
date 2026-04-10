"""
Welcome Screen for Smart Oral Station
Displays system status and start button
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.logger import Logger
from kivy.clock import Clock

import sys
sys.path.append('..')
from config import COLORS, THAI_TEXT, FONT_SIZES

class StatusIndicator(BoxLayout):
    """Status indicator widget"""
    
    def __init__(self, label_text, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint = (1, None)
        self.height = 50
        self.padding = [10, 5]
        self.spacing = 10
        
        # Status dot
        self.status_dot = Label(
            text='●',
            size_hint=(None, 1),
            width=30,
            font_size=24,
            color=COLORS['soft_grey']
        )
        
        # Label
        self.label = Label(
            text=label_text,
            size_hint=(0.7, 1),
            font_size=FONT_SIZES['body'],
            halign='left',
            valign='middle',
            color=COLORS['dark_grey']
        )
        self.label.bind(size=self.label.setter('text_size'))
        
        # Status text
        self.status_text = Label(
            text=THAI_TEXT['disconnected'],
            size_hint=(0.3, 1),
            font_size=FONT_SIZES['small'],
            halign='right',
            valign='middle',
            color=COLORS['dark_grey']
        )
        self.status_text.bind(size=self.status_text.setter('text_size'))
        
        self.add_widget(self.status_dot)
        self.add_widget(self.label)
        self.add_widget(self.status_text)
    
    def set_status(self, is_ready: bool):
        """Update status indicator"""
        if is_ready:
            self.status_dot.color = COLORS['success_green']
            self.status_text.text = THAI_TEXT['connected']
            self.status_text.color = COLORS['success_green']
        else:
            self.status_dot.color = COLORS['alert_red']
            self.status_text.text = THAI_TEXT['disconnected']
            self.status_text.color = COLORS['alert_red']

class WelcomeScreen(Screen):
    """Welcome/Standby screen"""
    
    def __init__(self, ws_service, **kwargs):
        super().__init__(**kwargs)
        self.ws_service = ws_service
        self.system_ready = False
        
        # Set up WebSocket callbacks
        self.ws_service.on_status_update = self.on_status_update
        self.ws_service.on_connection_change = self.on_connection_change
        
        # Build UI
        self.build_ui()
        
        # Request status periodically
        Clock.schedule_interval(self.request_status, 2)
    
    def build_ui(self):
        """Build the welcome screen UI"""
        # Main container
        main_layout = BoxLayout(orientation='vertical', padding=20, spacing=20)
        
        with main_layout.canvas.before:
            Color(*COLORS['white'])
            self.bg_rect = Rectangle(pos=main_layout.pos, size=main_layout.size)
        main_layout.bind(pos=self._update_bg, size=self._update_bg)
        
        # Header
        header = BoxLayout(orientation='vertical', size_hint=(1, 0.3), spacing=5)
        
        title = Label(
            text=THAI_TEXT['app_name'],
            font_size=FONT_SIZES['title'],
            bold=True,
            color=COLORS['light_blue'],
            size_hint=(1, 0.6)
        )
        
        subtitle = Label(
            text=THAI_TEXT['subtitle'],
            font_size=FONT_SIZES['subtitle'],
            color=COLORS['dark_grey'],
            size_hint=(1, 0.4)
        )
        
        header.add_widget(title)
        header.add_widget(subtitle)
        
        # Status section
        status_section = BoxLayout(orientation='vertical', size_hint=(1, 0.4), spacing=15)
        
        status_title = Label(
            text=THAI_TEXT['welcome'],
            font_size=FONT_SIZES['subtitle'],
            bold=True,
            color=COLORS['dark_grey'],
            size_hint=(1, 0.2)
        )
        
        # Status indicators
        status_grid = BoxLayout(orientation='vertical', spacing=10, size_hint=(1, 0.8))
        
        self.camera_status = StatusIndicator(THAI_TEXT['camera_status'])
        self.motor_status = StatusIndicator(THAI_TEXT['motor_status'])
        self.ai_status = StatusIndicator(THAI_TEXT['ai_status'])
        
        status_grid.add_widget(self.camera_status)
        status_grid.add_widget(self.motor_status)
        status_grid.add_widget(self.ai_status)
        
        status_section.add_widget(status_title)
        status_section.add_widget(status_grid)
        
        # Start button
        self.start_button = Button(
            text=THAI_TEXT['start_scan'],
            font_size=FONT_SIZES['button'],
            size_hint=(1, 0.2),
            background_normal='',
            background_color=COLORS['light_blue'],
            color=COLORS['white'],
            bold=True,
            disabled=True
        )
        self.start_button.bind(on_press=self.on_start_scan)
        
        # Overall status label
        self.status_label = Label(
            text=THAI_TEXT['not_ready'],
            font_size=FONT_SIZES['body'],
            color=COLORS['alert_red'],
            size_hint=(1, 0.1)
        )
        
        # Add all to main layout
        main_layout.add_widget(header)
        main_layout.add_widget(status_section)
        main_layout.add_widget(self.start_button)
        main_layout.add_widget(self.status_label)
        
        self.add_widget(main_layout)
    
    def _update_bg(self, instance, value):
        """Update background rectangle"""
        self.bg_rect.pos = instance.pos
        self.bg_rect.size = instance.size
    
    def on_status_update(self, status):
        """Handle status update from backend"""
        Logger.info(f"WelcomeScreen: Status update: {status}")
        
        # Update individual status indicators
        camera_ready = status.get('camera', {}).get('is_ready', False)
        motor_ready = status.get('motors', {}).get('is_ready', False)
        ai_ready = status.get('ai', {}).get('is_ready', False)
        
        self.camera_status.set_status(camera_ready)
        self.motor_status.set_status(motor_ready)
        self.ai_status.set_status(ai_ready)
        
        # Update overall status
        self.system_ready = camera_ready and motor_ready and ai_ready
        
        if self.system_ready:
            self.status_label.text = THAI_TEXT['ready']
            self.status_label.color = COLORS['success_green']
            self.start_button.disabled = False
            self.start_button.background_color = COLORS['light_blue']
        else:
            self.status_label.text = THAI_TEXT['not_ready']
            self.status_label.color = COLORS['alert_red']
            self.start_button.disabled = True
            self.start_button.background_color = COLORS['soft_grey']
    
    def on_connection_change(self, connected: bool):
        """Handle connection status change"""
        Logger.info(f"WelcomeScreen: Connection changed: {connected}")
        
        if not connected:
            # Set all to disconnected
            self.camera_status.set_status(False)
            self.motor_status.set_status(False)
            self.ai_status.set_status(False)
            self.system_ready = False
            self.status_label.text = THAI_TEXT['not_ready']
            self.status_label.color = COLORS['alert_red']
            self.start_button.disabled = True
            self.start_button.background_color = COLORS['soft_grey']
    
    def request_status(self, dt):
        """Request status from backend periodically"""
        if self.ws_service.is_connected:
            self.ws_service.get_status()
    
    def on_start_scan(self, instance):
        """Handle start scan button press"""
        if self.system_ready:
            Logger.info("WelcomeScreen: Starting scan")
            self.ws_service.start_scan()
            self.manager.current = 'scanning'
