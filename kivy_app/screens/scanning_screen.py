"""
Scanning Screen for Smart Oral Station
Displays real-time video feed and scanning progress
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.progressbar import ProgressBar
from kivy.graphics import Color, Rectangle
from kivy.graphics.texture import Texture
from kivy.logger import Logger
from kivy.clock import Clock
import io
from PIL import Image as PILImage

import sys
sys.path.append('..')
from config import COLORS, THAI_TEXT, FONT_SIZES

class ScanningScreen(Screen):
    """Scanning screen with live video feed"""
    
    def __init__(self, ws_service, **kwargs):
        super().__init__(**kwargs)
        self.ws_service = ws_service
        self.scan_progress = 0
        self.ai_detections = []
        
        # Set up WebSocket callbacks
        self.ws_service.on_video_frame = self.on_video_frame
        self.ws_service.on_ai_result = self.on_ai_result
        self.ws_service.on_status_update = self.on_status_update
        
        # Build UI
        self.build_ui()
    
    def build_ui(self):
        """Build the scanning screen UI"""
        # Main container
        main_layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        with main_layout.canvas.before:
            Color(*COLORS['white'])
            self.bg_rect = Rectangle(pos=main_layout.pos, size=main_layout.size)
        main_layout.bind(pos=self._update_bg, size=self._update_bg)
        
        # Header
        header = BoxLayout(orientation='horizontal', size_hint=(1, 0.1), spacing=10)
        
        title = Label(
            text=THAI_TEXT['scanning'],
            font_size=FONT_SIZES['title'],
            bold=True,
            color=COLORS['light_blue'],
            halign='left'
        )
        title.bind(size=title.setter('text_size'))
        
        header.add_widget(title)
        
        # Video feed container
        video_container = BoxLayout(orientation='vertical', size_hint=(1, 0.6), spacing=5)
        
        # Video display
        self.video_image = Image(
            size_hint=(1, 1),
            allow_stretch=True,
            keep_ratio=True
        )
        
        with self.video_image.canvas.before:
            Color(*COLORS['soft_grey'])
            self.video_bg = Rectangle(pos=self.video_image.pos, size=self.video_image.size)
        self.video_image.bind(pos=self._update_video_bg, size=self._update_video_bg)
        
        video_container.add_widget(self.video_image)
        
        # Progress section
        progress_section = BoxLayout(orientation='vertical', size_hint=(1, 0.15), spacing=5)
        
        # Progress bar
        self.progress_bar = ProgressBar(
            max=100,
            value=0,
            size_hint=(1, 0.4)
        )
        
        # Progress label
        self.progress_label = Label(
            text='0%',
            font_size=FONT_SIZES['body'],
            color=COLORS['dark_grey'],
            size_hint=(1, 0.3)
        )
        
        # Detection info
        self.detection_label = Label(
            text=THAI_TEXT['no_detection'],
            font_size=FONT_SIZES['body'],
            color=COLORS['success_green'],
            size_hint=(1, 0.3)
        )
        
        progress_section.add_widget(self.progress_bar)
        progress_section.add_widget(self.progress_label)
        progress_section.add_widget(self.detection_label)
        
        # Control buttons
        button_layout = BoxLayout(orientation='horizontal', size_hint=(1, 0.15), spacing=10)
        
        self.stop_button = Button(
            text=THAI_TEXT['stop_scan'],
            font_size=FONT_SIZES['button'],
            background_normal='',
            background_color=COLORS['warning_yellow'],
            color=COLORS['white'],
            bold=True
        )
        self.stop_button.bind(on_press=self.on_stop_scan)
        
        self.emergency_button = Button(
            text=THAI_TEXT['emergency_stop'],
            font_size=FONT_SIZES['button'],
            background_normal='',
            background_color=COLORS['alert_red'],
            color=COLORS['white'],
            bold=True
        )
        self.emergency_button.bind(on_press=self.on_emergency_stop)
        
        button_layout.add_widget(self.stop_button)
        button_layout.add_widget(self.emergency_button)
        
        # Add all to main layout
        main_layout.add_widget(header)
        main_layout.add_widget(video_container)
        main_layout.add_widget(progress_section)
        main_layout.add_widget(button_layout)
        
        self.add_widget(main_layout)
    
    def _update_bg(self, instance, value):
        """Update background rectangle"""
        self.bg_rect.pos = instance.pos
        self.bg_rect.size = instance.size
    
    def _update_video_bg(self, instance, value):
        """Update video background rectangle"""
        self.video_bg.pos = instance.pos
        self.video_bg.size = instance.size
    
    def on_enter(self):
        """Called when entering this screen"""
        Logger.info("ScanningScreen: Entered scanning screen")
        self.scan_progress = 0
        self.ai_detections = []
        self.update_progress(0)
    
    def on_video_frame(self, frame_data):
        """Handle video frame from backend"""
        try:
            # Convert bytes to PIL Image
            pil_image = PILImage.open(io.BytesIO(frame_data))
            
            # Convert to RGB if needed
            if pil_image.mode != 'RGB':
                pil_image = pil_image.convert('RGB')
            
            # Convert PIL Image to Kivy Texture
            img_data = pil_image.tobytes()
            texture = Texture.create(size=(pil_image.width, pil_image.height), colorfmt='rgb')
            texture.blit_buffer(img_data, colorfmt='rgb', bufferfmt='ubyte')
            texture.flip_vertical()
            
            # Update image widget
            self.video_image.texture = texture
            
        except Exception as e:
            Logger.error(f"ScanningScreen: Failed to process video frame: {e}")
    
    def on_ai_result(self, result):
        """Handle AI detection result"""
        Logger.info(f"ScanningScreen: AI result: {result}")
        
        detections = result.get('detections', [])
        
        if detections:
            # Update detection info
            num_detections = len(detections)
            max_score = max([d.get('score', 0) for d in detections])
            
            self.detection_label.text = f"{THAI_TEXT['detection_found']}: {num_detections} ({THAI_TEXT['score']}: {max_score:.2f})"
            self.detection_label.color = COLORS['alert_red']
            
            self.ai_detections = detections
        else:
            self.detection_label.text = THAI_TEXT['no_detection']
            self.detection_label.color = COLORS['success_green']
    
    def on_status_update(self, status):
        """Handle status update from backend"""
        # Update scan progress
        scan_state = status.get('scan', {})
        is_scanning = scan_state.get('is_scanning', False)
        progress = scan_state.get('progress', 0)
        
        if is_scanning:
            self.update_progress(progress)
            
            # Check if scan is complete
            if progress >= 100:
                Clock.schedule_once(lambda dt: self.on_scan_complete(), 1)
    
    def update_progress(self, progress):
        """Update progress bar and label"""
        self.scan_progress = progress
        self.progress_bar.value = progress
        self.progress_label.text = f'{int(progress)}%'
    
    def on_scan_complete(self):
        """Handle scan completion"""
        Logger.info("ScanningScreen: Scan complete")
        self.manager.current = 'result'
    
    def on_stop_scan(self, instance):
        """Handle stop scan button press"""
        Logger.info("ScanningScreen: Stopping scan")
        self.ws_service.stop_scan()
        self.manager.current = 'welcome'
    
    def on_emergency_stop(self, instance):
        """Handle emergency stop button press"""
        Logger.warning("ScanningScreen: Emergency stop!")
        self.ws_service.emergency_stop()
        self.manager.current = 'welcome'
