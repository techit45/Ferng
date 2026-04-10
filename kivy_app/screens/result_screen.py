"""
Result Screen for Smart Oral Station
Displays scan results and AI detections
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.logger import Logger

import sys
sys.path.append('..')
from config import COLORS, THAI_TEXT, FONT_SIZES

class DetectionCard(BoxLayout):
    """Card widget for displaying AI detection details"""
    
    def __init__(self, detection_num, detection_data, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.size_hint = (1, None)
        self.height = 120
        self.padding = 15
        self.spacing = 10
        
        # Background
        with self.canvas.before:
            Color(*COLORS['soft_grey'])
            self.bg_rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[10]
            )
        self.bind(pos=self._update_bg, size=self._update_bg)
        
        # Detection number and score
        header = BoxLayout(orientation='horizontal', size_hint=(1, 0.4))
        
        detection_label = Label(
            text=f"Detection #{detection_num}",
            font_size=FONT_SIZES['body'],
            bold=True,
            color=COLORS['dark_grey'],
            halign='left',
            size_hint=(0.6, 1)
        )
        detection_label.bind(size=detection_label.setter('text_size'))
        
        score = detection_data.get('score', 0)
        score_label = Label(
            text=f"{THAI_TEXT['score']}: {score:.2f}",
            font_size=FONT_SIZES['body'],
            color=COLORS['alert_red'] if score > 0.7 else COLORS['warning_yellow'],
            halign='right',
            size_hint=(0.4, 1),
            bold=True
        )
        score_label.bind(size=score_label.setter('text_size'))
        
        header.add_widget(detection_label)
        header.add_widget(score_label)
        
        # Position info
        bbox = detection_data.get('bbox', [0, 0, 0, 0])
        position_text = f"{THAI_TEXT['position']}: X:{int(bbox[0])}, Y:{int(bbox[1])}, W:{int(bbox[2])}, H:{int(bbox[3])}"
        
        position_label = Label(
            text=position_text,
            font_size=FONT_SIZES['small'],
            color=COLORS['dark_grey'],
            halign='left',
            size_hint=(1, 0.3)
        )
        position_label.bind(size=position_label.setter('text_size'))
        
        # Class info
        class_name = detection_data.get('class', 'Unknown')
        class_label = Label(
            text=f"Class: {class_name}",
            font_size=FONT_SIZES['small'],
            color=COLORS['dark_grey'],
            halign='left',
            size_hint=(1, 0.3)
        )
        class_label.bind(size=class_label.setter('text_size'))
        
        self.add_widget(header)
        self.add_widget(position_label)
        self.add_widget(class_label)
    
    def _update_bg(self, instance, value):
        """Update background rectangle"""
        self.bg_rect.pos = instance.pos
        self.bg_rect.size = instance.size

class ResultScreen(Screen):
    """Result screen displaying scan results"""
    
    def __init__(self, ws_service, **kwargs):
        super().__init__(**kwargs)
        self.ws_service = ws_service
        self.detections = []
        
        # Build UI
        self.build_ui()
    
    def build_ui(self):
        """Build the result screen UI"""
        # Main container
        main_layout = BoxLayout(orientation='vertical', padding=20, spacing=15)
        
        with main_layout.canvas.before:
            Color(*COLORS['white'])
            self.bg_rect = Rectangle(pos=main_layout.pos, size=main_layout.size)
        main_layout.bind(pos=self._update_bg, size=self._update_bg)
        
        # Header
        header = BoxLayout(orientation='vertical', size_hint=(1, 0.15), spacing=5)
        
        title = Label(
            text=THAI_TEXT['results'],
            font_size=FONT_SIZES['title'],
            bold=True,
            color=COLORS['light_blue']
        )
        
        self.subtitle = Label(
            text=THAI_TEXT['no_detection'],
            font_size=FONT_SIZES['subtitle'],
            color=COLORS['success_green']
        )
        
        header.add_widget(title)
        header.add_widget(self.subtitle)
        
        # Summary section
        summary_section = BoxLayout(orientation='vertical', size_hint=(1, 0.15), spacing=10)
        
        summary_bg = BoxLayout(orientation='vertical', padding=15)
        with summary_bg.canvas.before:
            Color(*COLORS['soft_grey'])
            self.summary_bg_rect = RoundedRectangle(
                pos=summary_bg.pos,
                size=summary_bg.size,
                radius=[10]
            )
        summary_bg.bind(pos=self._update_summary_bg, size=self._update_summary_bg)
        
        self.summary_label = Label(
            text='Waiting for scan results...',
            font_size=FONT_SIZES['body'],
            color=COLORS['dark_grey'],
            halign='center'
        )
        self.summary_label.bind(size=self.summary_label.setter('text_size'))
        
        summary_bg.add_widget(self.summary_label)
        summary_section.add_widget(summary_bg)
        
        # Detections scroll view
        scroll_view = ScrollView(size_hint=(1, 0.5))
        
        self.detections_layout = GridLayout(
            cols=1,
            spacing=10,
            size_hint_y=None,
            padding=[0, 10]
        )
        self.detections_layout.bind(minimum_height=self.detections_layout.setter('height'))
        
        scroll_view.add_widget(self.detections_layout)
        
        # Action buttons
        button_layout = BoxLayout(orientation='horizontal', size_hint=(1, 0.15), spacing=10)
        
        self.done_button = Button(
            text=THAI_TEXT['done'],
            font_size=FONT_SIZES['button'],
            background_normal='',
            background_color=COLORS['light_blue'],
            color=COLORS['white'],
            bold=True
        )
        self.done_button.bind(on_press=self.on_done)
        
        button_layout.add_widget(self.done_button)
        
        # Add all to main layout
        main_layout.add_widget(header)
        main_layout.add_widget(summary_section)
        main_layout.add_widget(scroll_view)
        main_layout.add_widget(button_layout)
        
        self.add_widget(main_layout)
    
    def _update_bg(self, instance, value):
        """Update background rectangle"""
        self.bg_rect.pos = instance.pos
        self.bg_rect.size = instance.size
    
    def _update_summary_bg(self, instance, value):
        """Update summary background"""
        self.summary_bg_rect.pos = instance.pos
        self.summary_bg_rect.size = instance.size
    
    def on_enter(self):
        """Called when entering this screen"""
        Logger.info("ResultScreen: Entered result screen")
        
        # Get AI detections from scanning screen
        scanning_screen = self.manager.get_screen('scanning')
        self.detections = scanning_screen.ai_detections if hasattr(scanning_screen, 'ai_detections') else []
        
        # Update UI
        self.update_results()
    
    def update_results(self):
        """Update the results display"""
        # Clear existing detection cards
        self.detections_layout.clear_widgets()
        
        num_detections = len(self.detections)
        
        if num_detections == 0:
            # No detections found
            self.subtitle.text = THAI_TEXT['no_detection']
            self.subtitle.color = COLORS['success_green']
            self.summary_label.text = 'No abnormalities detected in oral cavity\nOral health is good'
            
        else:
            # Detections found
            self.subtitle.text = THAI_TEXT['detection_found']
            self.subtitle.color = COLORS['alert_red']
            self.summary_label.text = f'{num_detections} abnormality(ies) detected\nPlease consult a dentist for further examination'
            
            # Add detection cards
            for i, detection in enumerate(self.detections, 1):
                card = DetectionCard(i, detection)
                self.detections_layout.add_widget(card)
    
    def on_done(self, instance):
        """Handle done button press"""
        Logger.info("ResultScreen: Done, returning to welcome screen")
        
        # Clear detections
        self.detections = []
        scanning_screen = self.manager.get_screen('scanning')
        if hasattr(scanning_screen, 'ai_detections'):
            scanning_screen.ai_detections = []
        
        # Return to welcome screen
        self.manager.current = 'welcome'
