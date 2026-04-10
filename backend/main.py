"""
Smart Oral Station - Python Backend
Handles hardware control (GPIO, Servos, Linear Actuator) and video streaming
Uses FastAPI with WebSocket for real-time communication with Flutter frontend
"""

import asyncio
import base64
import json
import time
import platform
from datetime import datetime
from typing import Optional, Dict, Any
import numpy as np
from PIL import Image
import io
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from pathlib import Path
import logging

# Optional OpenCV
try:
    import cv2
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False
    logging.warning("OpenCV not available, using Pillow for image processing")

# RAG and AI Services
from openrouter_service import get_openrouter_service
from rag_service import get_rag_service
from database import get_database
from tflite_detector import get_detector
from image_preprocessor import get_preprocessor

# Image Quality Bridge — แก้ domain gap ภาพกล้องคุณภาพต่ำ vs training data คุณภาพสูง
try:
    from image_quality_bridge import (
        assess_image_quality, enhance_for_detection,
        bridge_and_detect, bridge_and_detect_multi_angle
    )
    HAS_QUALITY_BRIDGE = True
    logging.getLogger(__name__).info("🌉 Image Quality Bridge loaded successfully")
except ImportError:
    HAS_QUALITY_BRIDGE = False
    logging.getLogger(__name__).warning("⚠️ Image Quality Bridge not available")

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Hardware control imports (simulated for now)
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    print("⚠️  RPi.GPIO not available - using simulation mode")
    GPIO_AVAILABLE = False


# ============================================================================
# Hardware Controller
# ============================================================================
class HardwareController:
    """Controls the linear actuator and servo motors"""
    
    def __init__(self):
        self.linear_actuator_position = 0  # 0 = retracted, 100 = fully extended
        self.pan_angle = 90  # 0-180 degrees
        self.tilt_angle = 90  # 0-180 degrees
        self.uv_sterilization_active = False
        self.system_ready = True
        
        if GPIO_AVAILABLE:
            self._init_gpio()
        else:
            print("📌 Hardware simulation mode active")
    
    def _init_gpio(self):
        """Initialize GPIO pins for hardware control"""
        try:
            GPIO.setmode(GPIO.BCM)

            # Define GPIO pins
            self.UV_RELAY_PIN = 17  # GPIO 17 for UV Sterilization Relay
            # self.LINEAR_PIN = 18
            # self.PAN_SERVO_PIN = 23
            # self.TILT_SERVO_PIN = 24

            # Setup UV Relay pin (Active LOW for most relays)
            GPIO.setup(self.UV_RELAY_PIN, GPIO.OUT)
            GPIO.output(self.UV_RELAY_PIN, GPIO.LOW)  # OFF by default (LOW = OFF for active-low relay)

            print("✅ GPIO initialized")
            print(f"   UV Relay: GPIO {self.UV_RELAY_PIN}")
        except Exception as e:
            print(f"⚠️  GPIO initialization failed: {e}")
            print("📌 Running in simulation mode (GPIO not available)")
            # Mark GPIO as unavailable
            global GPIO_AVAILABLE
            GPIO_AVAILABLE = False
    
    async def move_linear_actuator(self, position: int) -> Dict[str, Any]:
        """
        Move linear actuator to specified position
        Args:
            position: Target position (0-100)
        Returns:
            Status dict with current position
        """
        print(f"🔧 Moving linear actuator to position {position}%")
        
        # Simulate gradual movement
        start_pos = self.linear_actuator_position
        steps = abs(position - start_pos)
        
        for i in range(steps):
            if position > start_pos:
                self.linear_actuator_position += 1
            else:
                self.linear_actuator_position -= 1
            await asyncio.sleep(0.05)  # Simulate movement time
        
        self.linear_actuator_position = position
        
        return {
            "status": "success",
            "position": self.linear_actuator_position,
            "timestamp": datetime.now().isoformat()
        }
    
    async def set_pan_tilt(self, pan: Optional[int] = None, tilt: Optional[int] = None) -> Dict[str, Any]:
        """
        Control pan and tilt servos
        Args:
            pan: Pan angle (0-180), None to keep current
            tilt: Tilt angle (0-180), None to keep current
        """
        if pan is not None:
            self.pan_angle = max(0, min(180, pan))
            print(f"🔧 Pan servo set to {self.pan_angle}°")
        
        if tilt is not None:
            self.tilt_angle = max(0, min(180, tilt))
            print(f"🔧 Tilt servo set to {self.tilt_angle}°")
        
        await asyncio.sleep(0.5)  # Simulate servo movement
        
        return {
            "status": "success",
            "pan": self.pan_angle,
            "tilt": self.tilt_angle,
            "timestamp": datetime.now().isoformat()
        }
    
    async def home_position(self) -> Dict[str, Any]:
        """Return all actuators to home position"""
        print("🏠 Returning to home position")
        await self.move_linear_actuator(0)
        await self.set_pan_tilt(pan=90, tilt=90)
        return {"status": "success", "message": "Returned to home position"}
    
    def toggle_uv_sterilization(self, active: bool) -> Dict[str, Any]:
        """
        Toggle UV sterilization light via Relay
        Args:
            active: True to turn ON, False to turn OFF
        Returns:
            Status dict with UV state
        """
        self.uv_sterilization_active = active
        status = "ON" if active else "OFF"

        if GPIO_AVAILABLE and hasattr(self, 'UV_RELAY_PIN'):
            # Most relays are Active-LOW (LOW = ON, HIGH = OFF)
            # Adjust if your relay is Active-HIGH
            if active:
                GPIO.output(self.UV_RELAY_PIN, GPIO.HIGH)  # Turn ON
                print(f"💡 UV Sterilization: {status} (GPIO {self.UV_RELAY_PIN} → HIGH)")
            else:
                GPIO.output(self.UV_RELAY_PIN, GPIO.LOW)   # Turn OFF
                print(f"💡 UV Sterilization: {status} (GPIO {self.UV_RELAY_PIN} → LOW)")
        else:
            print(f"💡 UV Sterilization: {status} (SIMULATION MODE)")

        return {
            "status": "success",
            "uv_active": self.uv_sterilization_active,
            "timestamp": datetime.now().isoformat()
        }
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get current system status"""
        return {
            "system_ready": self.system_ready,
            "linear_position": self.linear_actuator_position,
            "pan_angle": self.pan_angle,
            "tilt_angle": self.tilt_angle,
            "uv_active": self.uv_sterilization_active,
            # Add status for web app
            "camera": {
                "is_ready": True  # Will be updated dynamically
            },
            "ai": {
                "is_ready": True  # AI handler is always ready
            },
            "scan": {
                "is_scanning": False,
                "progress": 0
            }
        }


# ============================================================================
# Video Stream Handler
# ============================================================================
class VideoStreamHandler:
    """Handles video capture and streaming from intraoral camera"""
    
    def __init__(self):
        self.camera = None
        self.is_streaming = False
        self.current_frame = None
        self.ai_detection_results = None
        self.camera_id = None
        self.camera_ready = False
        
    def find_camera(self) -> Optional[int]:
        """Find available USB camera"""
        print("🔍 Searching for USB camera...")

        is_linux = platform.system() == "Linux"

        if is_linux:
            # Try Raspberry Pi cameras first (faster), then USB cameras
            # - 19-25: Raspberry Pi cameras (pispbe, commonly at index 19)
            # - 0-5: Standard USB cameras
            camera_indices = list(range(19, 26)) + list(range(0, 6))
        else:
            # Mac/Windows: typically 0-3
            camera_indices = list(range(0, 4))
        
        for camera_id in camera_indices:
            try:
                # Use V4L2 backend on Linux for better Raspberry Pi compatibility
                if is_linux:
                    cap = cv2.VideoCapture(camera_id, cv2.CAP_V4L2)
                else:
                    cap = cv2.VideoCapture(camera_id)
                if cap.isOpened():
                    # Test if we can read a frame
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        print(f"✅ Found working camera at index {camera_id} (frame size: {frame.shape})")
                        cap.release()
                        return camera_id
                    cap.release()
            except Exception as e:
                print(f"⚠️  Camera index {camera_id} failed: {e}")
                continue
        
        print("⚠️  No working camera found")
        return None
        
    def start_camera(self, camera_id: Optional[int] = None) -> bool:
        """Initialize camera capture"""
        try:
            # Auto-detect camera if not specified
            if camera_id is None:
                camera_id = self.find_camera()
            
            if camera_id is None:
                print("⚠️  Camera not available - using dummy stream")
                self.camera_ready = False
                return False
            
            self.camera_id = camera_id
            # Use V4L2 backend on Linux, default on Mac/Windows
            if platform.system() == "Linux":
                self.camera = cv2.VideoCapture(camera_id, cv2.CAP_V4L2)
            else:
                self.camera = cv2.VideoCapture(camera_id)
            
            if not self.camera.isOpened():
                print("❌ Failed to open camera")
                self.camera_ready = False
                return False
            
            # Set camera properties optimized for speed and proper exposure
            # Resolution: 720p for better FPS (was 1080p)
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)   # HD width (ลดจาก 1920)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)   # HD height (ลดจาก 1080)
            self.camera.set(cv2.CAP_PROP_FPS, 30)              # 30 FPS
            self.camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M','J','P','G'))

            # Image quality settings - optimized for correct exposure
            # Focus settings
            self.camera.set(cv2.CAP_PROP_AUTOFOCUS, 1)        # Enable autofocus
            
            # Exposure and brightness - แก้ไขปัญหาสว่างเกิน
            self.camera.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25) # Auto exposure
            self.camera.set(cv2.CAP_PROP_EXPOSURE, -7)        # ลดเป็น -7 (มืดลง)
            self.camera.set(cv2.CAP_PROP_BRIGHTNESS, 100)     # ลดเป็น 100 (มืดลง)
            self.camera.set(cv2.CAP_PROP_CONTRAST, 40)        # ลดเล็กน้อย
            self.camera.set(cv2.CAP_PROP_SATURATION, 65)      # ปกติ
            self.camera.set(cv2.CAP_PROP_SHARPNESS, 130)      # ปานกลาง (ไม่ต้องสูงเกิน)
            self.camera.set(cv2.CAP_PROP_GAIN, 0)             # No gain
            
            # White balance
            self.camera.set(cv2.CAP_PROP_AUTO_WB, 1)          # Auto white balance
            
            print("✅ Camera settings optimized for proper exposure and FPS")
            print(f"   - Resolution: 1280x720 (for better FPS)")
            print(f"   - Exposure: -7 (darker for proper exposure)")
            print(f"   - Brightness: 100 (reduced from 140)")
            print(f"   - FPS Target: 30")
            
            # Test read multiple times (first frames might be dark)
            for i in range(5):
                ret, frame = self.camera.read()
                if ret and frame is not None:
                    print(f"✅ Camera initialized successfully (ID: {camera_id}, Resolution: {frame.shape[1]}x{frame.shape[0]})")
                    self.camera_ready = True
                    self.is_streaming = True
                    return True
            
            print("❌ Camera opened but cannot read frames after 5 attempts")
            self.camera_ready = False
            return False
            
        except Exception as e:
            print(f"❌ Camera initialization failed: {e}")
            import traceback
            traceback.print_exc()
            self.camera_ready = False
            return False
    
    def generate_dummy_frame(self) -> np.ndarray:
        """Generate a dummy frame for testing without camera"""
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        
        # Add gradient background
        for i in range(720):
            frame[i, :] = [int(50 + i * 0.1), int(100 + i * 0.05), int(150 - i * 0.1)]
        
        # Add text
        timestamp = datetime.now().strftime("%H:%M:%S")
        cv2.putText(frame, "Smart Oral Station", (400, 300), 
                   cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
        cv2.putText(frame, f"Dummy Camera Feed - {timestamp}", (350, 400), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (200, 200, 200), 2)
        
        # Draw a circle (simulating camera view)
        cv2.circle(frame, (640, 360), 200, (0, 174, 239), 3)
        
        return frame
    
    def get_frame(self) -> Optional[np.ndarray]:
        """Capture a single frame from camera or generate dummy"""
        if self.camera and self.camera.isOpened():
            ret, frame = self.camera.read()
            if ret:
                self.current_frame = frame
                return frame
            else:
                print(f"⚠️ Camera read failed, attempting to reconnect...")
                # Try to reconnect
                if self.camera_id is not None:
                    self.camera.release()
                    time.sleep(0.5)
                    if self.start_camera():
                        print("✅ Camera reconnected successfully")
                        ret, frame = self.camera.read()
                        if ret:
                            return frame
                print(f"❌ Reconnect failed, using dummy frame")
        else:
            print(f"⚠️ Camera not available, attempting to find camera...")
            # Try to find and start camera
            camera_id = self.find_camera()
            if camera_id is not None:
                if self.start_camera():
                    print("✅ Camera found and started")
                    ret, frame = self.camera.read()
                    if ret:
                        return frame

        # Return dummy frame if camera not available
        return self.generate_dummy_frame()
    
    def add_ai_overlay(self, frame: np.ndarray) -> np.ndarray:
        """Add AI detection overlay to frame"""
        if self.ai_detection_results:
            # Draw bounding box (example)
            x, y, w, h = self.ai_detection_results.get("bbox", [400, 200, 300, 250])
            confidence = self.ai_detection_results.get("confidence", 0.85)
            
            # Draw rectangle
            color = (0, 0, 255) if confidence > 0.7 else (0, 165, 255)
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 3)
            
            # Add label
            label = f"Lesion Detected: {confidence*100:.1f}%"
            cv2.putText(frame, label, (x, y - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        return frame
    
    def release_camera(self):
        """Release camera resources"""
        if self.camera:
            self.camera.release()
            print("📹 Camera released")


# ============================================================================
# AI Inference Handler
# ============================================================================
class AIInferenceHandler:
    """Handles AI inference for oral lesion detection with RAG-enhanced recommendations
    
    ⚠️  CURRENT MODE: MOCK DATA (Roboflow model not yet integrated)
    
    Mock Detection Scenarios:
    1. Normal (30%) - No abnormalities
    2. White Patch (25%) - Leukoplakia (precancerous)
    3. Oral Lesion (20%) - Suspicious area
    4. Multiple Findings (15%) - 2-3 different issues
    5. Ulcer (10%) - Serious finding requiring immediate attention
    
    Each detection includes:
    - Bounding box [x, y, width, height]
    - Confidence score (0.65-0.97)
    - Class name (White Patch, Red Patch, Oral Lesion, Ulcer)
    - Description for clinical context
    
    TODO: Integrate Roboflow model when ready
    Steps:
    1. Sign up at https://roboflow.com
    2. Train/upload oral health detection model
    3. Get API key and model endpoint
    4. Replace analyze_frame() implementation with Roboflow inference
    
    Example Roboflow integration:
        from roboflow import Roboflow
        rf = Roboflow(api_key="YOUR_API_KEY")
        project = rf.workspace().project("oral-health-detection")
        model = project.version(1).model
        result = model.predict(frame, confidence=40)
    """
    
    def __init__(self):
        self.model_loaded = False
        # TODO: Initialize Roboflow model here
        # self.model = self._load_roboflow_model()
        
        # Initialize RAG and AI services
        self.rag_service = get_rag_service()
        self.openrouter_service = get_openrouter_service()
        self.db = get_database()
        
        # Initialize detector (Ultralytics .pt, Cloud API, TFLite, or Mock)
        try:
            self.detector = get_detector(
                model_path="models/best.pt",
                conf_threshold=0.25,
                use_cloud_api=False  # Use local .pt model as default
            )
            self.use_real_model = True
            detector_type = type(self.detector).__name__
            logger.info(f"🤖 AI Handler initialized with {detector_type} + RAG support")
        except Exception as e:
            logger.warning(f"⚠️  Detector unavailable: {e}")
            logger.info("🤖 Falling back to internal MOCK detection mode")
            self.detector = None
            self.use_real_model = False
    
    async def analyze_frame(self, frame: np.ndarray, patient_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Analyze frame for oral lesions using AI model with Quality Bridge
        Falls back to MOCK data if model unavailable
        
        Args:
            frame: Input BGR image from camera
            patient_id: Optional patient ID for context
            
        Returns:
            Detection results with bounding boxes, scores, and classes
        """
        if self.use_real_model and self.detector:
            logger.info("🔍 Analyzing frame with detector...")
            
            try:
                # Use Quality Bridge for multi-pass detection if available
                if HAS_QUALITY_BRIDGE:
                    logger.info("🌉 Using Quality Bridge for adaptive enhancement + multi-pass detection")
                    detections, quality_report = bridge_and_detect(
                        frame, self.detector,
                        use_multi_pass=True,
                        max_variants=3
                    )
                    
                    detection_results = {
                        "detected": len(detections) > 0,
                        "detections": detections,
                        "total_detections": len(detections),
                        "timestamp": datetime.now().isoformat(),
                        "model_version": type(self.detector).__name__,
                        "confidence_threshold": self.detector.conf_threshold,
                        "image_quality": {
                            "score": quality_report.quality_score,
                            "overall": quality_report.overall_quality,
                            "blur": quality_report.blur_score,
                            "brightness": quality_report.brightness,
                            "strategy": quality_report.recommended_strategy
                        }
                    }
                else:
                    # Standard single-pass detection
                    detections = self.detector.detect(frame)
                    detection_results = {
                        "detected": len(detections) > 0,
                        "detections": detections,
                        "total_detections": len(detections),
                        "timestamp": datetime.now().isoformat(),
                        "model_version": "ONNX YOLOv5/v8",
                        "confidence_threshold": self.detector.conf_threshold
                    }
                
                logger.info(f"📊 Detection complete: {len(detections)} findings")
                return detection_results
                
            except Exception as e:
                logger.error(f"❌ Detection failed: {e}")
                logger.info("⚠️  Falling back to MOCK mode")
                # Fall through to mock mode
        
        # Mock detection fallback
        await asyncio.sleep(0.8)
        logger.info("🔍 Using MOCK detection mode...")
        
        import random
        scenario = random.random()
        detections = []
        
        if scenario < 0.30:
            logger.info("✅ Mock Result: Normal")
        elif scenario < 0.55:
            logger.info("⚠️  Mock Result: White Patch")
            detections.append({
                "bbox": [280, 190, 95, 75],
                "score": random.uniform(0.75, 0.92),
                "class": "White Patch",
                "description": "Leukoplakia - precancerous white patches"
            })
        elif scenario < 0.75:
            logger.info("⚠️  Mock Result: Oral Lesion")
            detections.append({
                "bbox": [450, 320, 120, 85],
                "score": random.uniform(0.80, 0.95),
                "class": "Oral Lesion",
                "description": "Suspicious lesion"
            })
        else:
            logger.info("🔴 Mock Result: Ulcer")
            detections.append({
                "bbox": [310, 250, 110, 95],
                "score": random.uniform(0.85, 0.97),
                "class": "Ulcer",
                "description": "Non-healing ulcer"
            })
        
        return {
            "detected": len(detections) > 0,
            "detections": detections,
            "total_detections": len(detections),
            "timestamp": datetime.now().isoformat(),
            "model_version": "MOCK_v1.0",
            "confidence_threshold": 0.40
        }
    
    async def generate_recommendations(self, detection_results: Dict[str, Any], 
                                     patient_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate detailed recommendations using RAG and OpenRouter AI
        
        Args:
            detection_results: Results from analyze_frame
            patient_id: Optional patient ID for personalized recommendations
            
        Returns:
            Dict with detailed AI-generated recommendations
        """
        try:
            logger.info(f"📊 Generating RAG recommendations for patient: {patient_id}")
            
            # Build comprehensive context using RAG
            rag_context = self.rag_service.build_comprehensive_context(
                detection_results=detection_results,
                patient_id=patient_id,
                image_data=None  # Could include image bytes if needed
            )
            
            # Generate recommendations using OpenRouter AI
            recommendations = self.openrouter_service.generate_recommendations(
                detection_results=detection_results,
                patient_data=rag_context.get("patient_data"),
                risk_factors=rag_context.get("risk_factors"),
                dataset_context=rag_context.get("dataset_context")
            )
            
            logger.info(f"✅ Generated recommendations: {recommendations.get('success')}")
            
            return {
                "success": recommendations.get("success", False),
                "recommendations": recommendations.get("recommendations", ""),
                "model_used": recommendations.get("model_used", "unknown"),
                "rag_context_used": {
                    "has_patient_data": rag_context.get("patient_data") is not None,
                    "has_risk_factors": rag_context.get("risk_factors") is not None,
                    "similar_cases_found": len(rag_context.get("similar_cases", []))
                },
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Error generating recommendations: {e}")
            return {
                "success": False,
                "error": str(e),
                "recommendations": "Unable to generate AI recommendations. Please consult with a healthcare professional.",
                "timestamp": datetime.now().isoformat()
            }


# ============================================================================
# FastAPI Application
# ============================================================================
app = FastAPI(title="Smart Oral Station API", version="1.0.0")

# CORS middleware for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for web UI
web_app_path = Path(__file__).parent.parent / "web_app"
if web_app_path.exists():
    app.mount("/static", StaticFiles(directory=str(web_app_path)), name="static")
    print(f"✅ Web UI mounted at /static from {web_app_path}")

# Initialize controllers
hardware = HardwareController()
video_stream = VideoStreamHandler()
ai_handler = AIInferenceHandler()

# Initialize image preprocessor with optimal settings for oral health imaging
# Note: For faster processing, you can disable denoising (slowest step)
USE_PREPROCESSING = True  # Set to False to disable preprocessing
USE_ADVANCED_MODE = False  # ปิดเพื่อความเร็ว (Advanced mode ช้ามาก ~1200ms)
USE_QUALITY_BRIDGE = HAS_QUALITY_BRIDGE  # ใช้ Quality Bridge แก้ domain gap

if USE_QUALITY_BRIDGE:
    logger.info("🌉 Quality Bridge: ENABLED — adaptive enhancement based on image quality")
    logger.info("   ภาพจะถูกประเมินคุณภาพอัตโนมัติ และเลือก enhancement strategy ที่เหมาะสม")
    logger.info("   Multi-pass detection: รันหลายรอบเพื่อจับรอยโรคที่อาจพลาด")

if USE_PREPROCESSING:
    image_preprocessor = get_preprocessor(
        target_size=None,  # Keep original resolution for AI
        denoise=False,     # ปิดเพื่อความเร็ว (ช้าที่สุด ~770ms)
        enhance_contrast=True,  # Improve lesion visibility with CLAHE (~20ms)
        sharpen=True,      # Enhance edge definition (~15ms)
        color_correct=True, # Optimize colors for tissue analysis (~5ms)
        advanced_mode=USE_ADVANCED_MODE
    )
    logger.info("🎨 Image preprocessing: ENABLED (Fast mode - denoise OFF)")
else:
    image_preprocessor = None
    logger.info("⚠️  Image preprocessing: DISABLED (faster but lower quality)")

# Active WebSocket connections
active_connections: list[WebSocket] = []


# ============================================================================
# WebSocket Connection Manager
# ============================================================================
async def broadcast_message(message: Dict[str, Any]):
    """Broadcast message to all connected clients"""
    for connection in active_connections:
        try:
            await connection.send_json(message)
        except:
            active_connections.remove(connection)


# ============================================================================
# REST API Endpoints
# ============================================================================
@app.get("/")
async def root():
    """Serve the web UI"""
    web_index = web_app_path / "index.html"
    if web_index.exists():
        return FileResponse(web_index, headers={"Cache-Control": "no-cache, no-store, must-revalidate"})
    return {
        "status": "online",
        "service": "Smart Oral Station Backend",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/status")
async def get_status():
    """Get system status"""
    status = hardware.get_system_status()
    # Update camera status dynamically
    status["camera"]["is_ready"] = video_stream.camera_ready
    return status


@app.post("/api/hardware/home")
async def hardware_home():
    """Return hardware to home position"""
    result = await hardware.home_position()
    await broadcast_message({
        "type": "hardware_status",
        "data": hardware.get_system_status()
    })
    return result


@app.post("/api/analyze_images")
async def analyze_images(data: dict):
    """
    Analyze 4 oral images with ONNX detector
    
    Request body:
    {
        "images": ["base64_image_1", "base64_image_2", "base64_image_3", "base64_image_4"],
        "patient_id": "optional_patient_id"
    }
    
    Returns:
        Detection results with bounding boxes and risk assessment
    """
    try:
        images_b64 = data.get("images", [])
        patient_id = data.get("patient_id", None)
        
        if len(images_b64) != 4:
            return {
                "success": False,
                "error": "Expected 4 images (front, left, right, palate)"
            }
        
        # Decode base64 images to numpy arrays
        images = []
        for idx, img_b64 in enumerate(images_b64):
            try:
                # Remove data URL prefix if present
                if "," in img_b64:
                    img_b64 = img_b64.split(",")[1]
                
                # Decode base64 to bytes
                img_bytes = base64.b64decode(img_b64)
                
                # Convert to numpy array
                nparr = np.frombuffer(img_bytes, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if img is None:
                    raise ValueError(f"Failed to decode image {idx+1}")
                
                # Apply Quality Bridge enhancement (adaptive based on image quality)
                if USE_QUALITY_BRIDGE:
                    quality_report = assess_image_quality(img)
                    img = enhance_for_detection(img, quality_report=quality_report)
                    logger.info(f"✓ Image {idx+1} decoded + Quality Bridge enhanced: {img.shape} "
                                f"(quality={quality_report.quality_score:.0f}, strategy={quality_report.recommended_strategy})")
                elif USE_PREPROCESSING and image_preprocessor:
                    img = image_preprocessor.preprocess(img, verbose=True)
                    logger.info(f"✓ Image {idx+1} decoded and preprocessed: {img.shape}")
                else:
                    logger.info(f"✓ Image {idx+1} decoded (no preprocessing): {img.shape}")
                
                images.append(img)
                
            except Exception as e:
                logger.error(f"❌ Failed to decode image {idx+1}: {e}")
                return {
                    "success": False,
                    "error": f"Failed to decode image {idx+1}: {str(e)}"
                }
        
        # Run detection on all 4 images
        if ai_handler.use_real_model and ai_handler.detector:
            logger.info("🔍 Running ONNX multi-angle detection...")
            detection_results = ai_handler.detector.detect_multi_angle(images)
        else:
            logger.info("⚠️  Using MOCK detection mode...")
            # Fallback to mock single frame detection
            detection_results = await ai_handler.analyze_frame(images[0], patient_id)
        
        # Generate AI recommendations
        if detection_results.get("detected"):
            logger.info("🤖 Generating RAG-enhanced recommendations...")
            recommendations = await ai_handler.generate_recommendations(
                detection_results,
                patient_id
            )
            detection_results["recommendations"] = recommendations
        
        detection_results["success"] = True
        return detection_results
        
    except Exception as e:
        logger.error(f"❌ Analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e)
        }


@app.post("/api/analyze_with_llm")
async def analyze_with_llm(data: dict):
    """
    Analyze oral cavity image with GPT-4o Vision via OpenRouter

    Request body:
    {
        "image": "base64_image_or_data_url",
        "patient_data": {"age": 35, "gender": "Male"},
        "risk_factors": {"tobacco_use": "Yes", ...},
        "yolo_detections": [...]  (optional)
    }
    """
    try:
        image_b64 = data.get("image", "")
        patient_data = data.get("patient_data", None)
        risk_factors = data.get("risk_factors", None)
        yolo_detections = data.get("yolo_detections", None)
        language = data.get("language", "th")

        if not image_b64:
            return {"success": False, "error": "No image provided"}

        # Remove data URL prefix if present
        if "," in image_b64:
            image_b64 = image_b64.split(",")[1]

        logger.info(f"🔍 LLM Vision analysis via REST API (lang={language})...")
        openrouter = get_openrouter_service()
        result = openrouter.analyze_image_with_vision(
            image_base64=image_b64,
            patient_data=patient_data,
            risk_factors=risk_factors,
            yolo_detections=yolo_detections,
            language=language
        )

        if result.get("success"):
            logger.info(f"✅ LLM Vision complete: {result.get('model_used')}")
        else:
            logger.error(f"❌ LLM Vision failed: {result.get('error')}")

        return result

    except Exception as e:
        logger.error(f"❌ LLM Vision REST error: {e}")
        return {"success": False, "error": str(e)}


@app.get("/results/{reference_id}")
async def get_results(reference_id: str):
    """
    View scan results by reference ID
    This is accessed when scanning QR code from mobile devices
    
    TODO: Implement database storage to retrieve actual results
    For now, returns a simple message page
    """
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Smart Oral Station - Results</title>
        <link href="https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;700&display=swap" rel="stylesheet">
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                font-family: 'Roboto', sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 20px;
            }}
            .container {{
                background: white;
                border-radius: 20px;
                padding: 40px;
                max-width: 600px;
                width: 100%;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                text-align: center;
            }}
            .logo {{
                font-size: 48px;
                margin-bottom: 20px;
            }}
            h1 {{
                color: #667eea;
                font-size: 32px;
                margin-bottom: 10px;
            }}
            .ref-id {{
                background: #f5f5f5;
                padding: 15px;
                border-radius: 10px;
                margin: 30px 0;
                font-family: monospace;
                font-size: 18px;
                color: #333;
            }}
            .message {{
                color: #666;
                line-height: 1.8;
                margin: 20px 0;
                font-size: 16px;
            }}
            .info-box {{
                background: #e3f2fd;
                border-left: 4px solid #2196F3;
                padding: 20px;
                border-radius: 8px;
                margin: 30px 0;
                text-align: left;
            }}
            .info-box h3 {{
                color: #1976D2;
                margin-bottom: 10px;
                font-size: 18px;
            }}
            .info-box p {{
                color: #555;
                line-height: 1.6;
                margin: 5px 0;
            }}
            .btn {{
                display: inline-block;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 15px 40px;
                border-radius: 50px;
                text-decoration: none;
                margin-top: 30px;
                font-size: 16px;
                font-weight: 500;
                transition: transform 0.2s;
            }}
            .btn:hover {{
                transform: translateY(-2px);
                box-shadow: 0 10px 20px rgba(102, 126, 234, 0.4);
            }}
            .status {{
                display: inline-block;
                background: #4CAF50;
                color: white;
                padding: 8px 20px;
                border-radius: 20px;
                font-size: 14px;
                margin: 20px 0;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="logo">🦷</div>
            <h1>Smart Oral Station</h1>
            <div class="status">✓ ระบบทำงานปกติ</div>
            
            <div class="ref-id">
                รหัสอ้างอิง: {reference_id}
            </div>
            
            <div class="message">
                <p>ขอบคุณที่ใช้บริการ Smart Oral Station</p>
                <p>ผลการตรวจของคุณได้รับการบันทึกเรียบร้อยแล้ว</p>
            </div>
            
            <div class="info-box">
                <h3>📋 การเข้าถึงผลการตรวจ</h3>
                <p><strong>ผลการตรวจฉบับเต็ม</strong> สามารถดูได้บนเครื่อง Smart Oral Station ณ จุดบริการ</p>
                <p><strong>คำแนะนำจาก AI:</strong> รายงานรวมคำแนะนำสุขภาพช่องปากและการดูแลที่เหมาะสม</p>
                <p><strong>การติดตามผล:</strong> หากพบความผิดปกติ กรุณาปรึกษาทันตแพทย์ภายใน 1-2 สัปดาห์</p>
            </div>
            
            <div class="info-box">
                <h3>🏥 ต้องการความช่วยเหลือเพิ่มเติม?</h3>
                <p>หากมีคำถามเกี่ยวกับผลการตรวจ กรุณาติดต่อ:</p>
                <p>📞 โทร: 02-XXX-XXXX</p>
                <p>📧 Email: support@smartoralstation.com</p>
            </div>
            
            <a href="/" class="btn">
                กลับสู่หน้าหลัก
            </a>
        </div>
    </body>
    </html>
    """
    
    return HTMLResponse(content=html_content)


# ============================================================================
# WebSocket Endpoint for Real-time Communication
# ============================================================================
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    Main WebSocket endpoint for real-time communication
    Handles commands from Flutter and sends video frames + status updates
    """
    await websocket.accept()
    active_connections.append(websocket)
    print(f"✅ WebSocket client connected. Total connections: {len(active_connections)}")
    
    # Send initial status
    await websocket.send_json({
        "type": "connection_established",
        "data": hardware.get_system_status()
    })
    
    # Start video streaming flag
    streaming = False
    
    try:
        # Create concurrent tasks for receiving commands and sending frames
        async def receive_commands():
            nonlocal streaming
            while True:
                try:
                    # Receive command from Flutter
                    data = await websocket.receive_json()
                    command = data.get("command")
                    params = data.get("params", {})
                    
                    print(f"📨 Received command: {command}")
                    
                    # Process commands
                    if command == "START_SCAN":
                        streaming = True
                        if not video_stream.camera_ready:
                            video_stream.start_camera()
                        await websocket.send_json({
                            "type": "scan_started",
                            "data": {"status": "Screening started"}
                        })
                    
                    elif command == "STOP_SCAN":
                        streaming = False
                        await websocket.send_json({
                            "type": "scan_stopped",
                            "data": {"status": "Screening stopped"}
                        })

                    elif command == "RECONNECT_CAMERA":
                        print("🔄 Reconnecting camera...")
                        streaming = False

                        # Release current camera
                        if video_stream.camera:
                            video_stream.camera.release()
                            video_stream.camera = None
                            video_stream.camera_ready = False

                        # Wait a moment
                        await asyncio.sleep(0.5)

                        # Try to find and reconnect camera
                        camera_id = video_stream.find_camera()
                        if camera_id is not None:
                            if video_stream.start_camera():
                                print("✅ Camera reconnected successfully")
                                await websocket.send_json({
                                    "type": "camera_reconnected",
                                    "data": {"status": "Camera reconnected", "camera_id": camera_id}
                                })
                            else:
                                print("❌ Failed to start camera after reconnect")
                                await websocket.send_json({
                                    "type": "error",
                                    "message": "Failed to start camera"
                                })
                        else:
                            print("❌ Camera not found")
                            await websocket.send_json({
                                "type": "error",
                                "message": "Camera not found"
                            })

                    elif command == "GET_STATUS":
                        status = hardware.get_system_status()
                        status["camera"]["is_ready"] = video_stream.camera_ready
                        await websocket.send_json({
                            "type": "status_update",
                            "data": status
                        })
                    
                    elif command == "GET_SERVER_ADDRESS":
                        # Get server's IP address for QR code generation
                        import socket
                        try:
                            # Get local IP address
                            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                            s.connect(("8.8.8.8", 80))
                            local_ip = s.getsockname()[0]
                            s.close()
                            server_url = f"http://{local_ip}:8000"
                        except Exception as e:
                            logger.warning(f"Could not detect IP: {e}")
                            server_url = "http://localhost:8000"
                        
                        await websocket.send_json({
                            "type": "server_address",
                            "data": {"address": server_url}
                        })
                        logger.info(f"📡 Sent server address: {server_url}")
                    
                    elif command == "ANALYZE_FRAME":
                        patient_id = params.get("patient_id", None)
                        frame = video_stream.get_frame()
                        if frame is not None:
                            # Apply Quality Bridge or basic preprocessing
                            if USE_QUALITY_BRIDGE:
                                # Quality Bridge will handle enhancement inside analyze_frame
                                frame_processed = frame  # bridge_and_detect does its own enhancement
                            elif USE_PREPROCESSING and image_preprocessor:
                                frame_processed = image_preprocessor.preprocess(frame, verbose=False)
                            else:
                                frame_processed = frame
                            
                            # Analyze frame with optional patient context
                            ai_result = await ai_handler.analyze_frame(frame_processed, patient_id)
                            video_stream.ai_detection_results = ai_result if ai_result["detected"] else None
                            
                            # Send detection results
                            await websocket.send_json({
                                "type": "ai_result",
                                "data": ai_result
                            })
                            
                            # Generate detailed recommendations with RAG
                            if ai_result.get("detected"):
                                logger.info("🤖 Generating RAG-enhanced recommendations...")
                                recommendations = await ai_handler.generate_recommendations(
                                    ai_result, 
                                    patient_id
                                )
                                await websocket.send_json({
                                    "type": "ai_recommendations",
                                    "data": recommendations
                                })
                        else:
                            await websocket.send_json({
                                "type": "error",
                                "data": {"message": "No frame available"}
                            })
                    
                    elif command == "GET_RECOMMENDATIONS":
                        # Endpoint to get recommendations for existing detection
                        detection_data = params.get("detection_results", {})
                        patient_id = params.get("patient_id", None)

                        recommendations = await ai_handler.generate_recommendations(
                            detection_data,
                            patient_id
                        )
                        await websocket.send_json({
                            "type": "ai_recommendations",
                            "data": recommendations
                        })

                    elif command == "ANALYZE_MULTI_ANGLE":
                        # Analyze 4-angle images
                        try:
                            images_b64 = data.get("images", [])
                            patient_id = params.get("patient_id", None)

                            if len(images_b64) != 4:
                                await websocket.send_json({
                                    "type": "error",
                                    "message": "Expected 4 images (Front, Left, Right, Palate)"
                                })
                                continue

                            logger.info(f"📸 Received 4 images for multi-angle analysis")

                            # Decode base64 images to numpy arrays
                            images = []
                            for idx, img_b64 in enumerate(images_b64):
                                try:
                                    # Remove data URL prefix if present
                                    if "," in img_b64:
                                        img_b64 = img_b64.split(",")[1]

                                    # Decode base64 to bytes
                                    img_bytes = base64.b64decode(img_b64)

                                    # Convert to numpy array
                                    nparr = np.frombuffer(img_bytes, np.uint8)
                                    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

                                    if img is None:
                                        raise ValueError(f"Failed to decode image {idx+1}")

                                    # Apply Quality Bridge or basic preprocessing
                                    if USE_QUALITY_BRIDGE:
                                        qr = assess_image_quality(img)
                                        img = enhance_for_detection(img, quality_report=qr)
                                        logger.info(f"✓ Image {idx+1}: Quality Bridge (score={qr.quality_score:.0f}, strategy={qr.recommended_strategy})")
                                    elif USE_PREPROCESSING and image_preprocessor:
                                        img = image_preprocessor.preprocess(img, verbose=True)
                                        logger.info(f"✓ Image {idx+1} preprocessed: {img.shape}")
                                    else:
                                        logger.info(f"✓ Image {idx+1} decoded: {img.shape}")

                                    images.append(img)

                                except Exception as e:
                                    logger.error(f"❌ Failed to decode image {idx+1}: {e}")
                                    await websocket.send_json({
                                        "type": "error",
                                        "message": f"Failed to decode image {idx+1}: {str(e)}"
                                    })
                                    continue

                            # Run detection on all 4 images
                            if ai_handler.use_real_model and ai_handler.detector:
                                detector_name = type(ai_handler.detector).__name__
                                logger.info(f"🔍 Running multi-angle detection with {detector_name}...")
                                detection_results = ai_handler.detector.detect_multi_angle(images)

                                # DEBUG: Log detailed detection results
                                logger.info(f"📊 DEBUG - Total detections: {detection_results.get('total_detections', 0)}")
                                logger.info(f"📊 DEBUG - Detected flag: {detection_results.get('detected', False)}")
                                for angle_res in detection_results.get('angle_results', []):
                                    logger.info(f"   Angle {angle_res.get('angle')}: {angle_res.get('detection_count', 0)} detections")
                                    for det in angle_res.get('detections', []):
                                        logger.info(f"      - {det.get('class_name')}: {det.get('score', 0):.2%} at {det.get('bbox')}")
                            else:
                                logger.info("⚠️  Using MOCK detection mode...")
                                # Fallback to mock single frame detection
                                detection_results = await ai_handler.analyze_frame(images[0], patient_id)

                            # Add base64 images back to results for display
                            if "angle_results" in detection_results:
                                for idx, angle_result in enumerate(detection_results["angle_results"]):
                                    if idx < len(images_b64):
                                        angle_result["image_base64"] = images_b64[idx]

                            # Generate AI recommendations if detections found
                            if detection_results.get("detected"):
                                logger.info("🤖 Generating RAG-enhanced recommendations...")
                                recommendations = await ai_handler.generate_recommendations(
                                    detection_results,
                                    patient_id
                                )
                                detection_results["recommendations"] = recommendations

                            # Send result back to Flutter
                            await websocket.send_json({
                                "type": "multi_angle_result",
                                "data": detection_results
                            })

                            logger.info(f"✅ Multi-angle analysis complete: {detection_results.get('total_detections', 0)} detections")

                        except Exception as e:
                            logger.error(f"❌ Multi-angle analysis failed: {e}")
                            import traceback
                            traceback.print_exc()
                            await websocket.send_json({
                                "type": "error",
                                "message": f"Analysis failed: {str(e)}"
                            })

                    elif command == "ANALYZE_WITH_LLM":
                        # Analyze image using LLM Vision (GPT-4o multimodal)
                        try:
                            image_b64 = data.get("image", "")
                            patient_data = params.get("patient_data", None)
                            risk_factors = params.get("risk_factors", None)
                            yolo_detections = params.get("yolo_detections", None)

                            if not image_b64:
                                await websocket.send_json({
                                    "type": "error",
                                    "message": "No image provided for LLM analysis"
                                })
                                continue

                            # Remove data URL prefix if present
                            if "," in image_b64:
                                image_b64 = image_b64.split(",")[1]

                            logger.info("🔍 Starting LLM Vision analysis...")
                            await websocket.send_json({
                                "type": "llm_vision_progress",
                                "data": {"status": "analyzing", "message": "กำลังวิเคราะห์ภาพด้วย AI..."}
                            })

                            # Call OpenRouter Vision API
                            openrouter = get_openrouter_service()
                            result = openrouter.analyze_image_with_vision(
                                image_base64=image_b64,
                                patient_data=patient_data,
                                risk_factors=risk_factors,
                                yolo_detections=yolo_detections
                            )

                            await websocket.send_json({
                                "type": "llm_vision_result",
                                "data": result
                            })

                            if result.get("success"):
                                logger.info(f"✅ LLM Vision analysis complete using {result.get('model_used')}")
                            else:
                                logger.error(f"❌ LLM Vision failed: {result.get('error')}")

                        except Exception as e:
                            logger.error(f"❌ LLM Vision analysis error: {e}")
                            await websocket.send_json({
                                "type": "llm_vision_result",
                                "data": {"success": False, "error": str(e)}
                            })

                    elif command == "TOGGLE_UV":
                        # Toggle UV sterilization light
                        try:
                            active = params.get("active", not hardware.uv_sterilization_active)  # Toggle if not specified
                            result = hardware.toggle_uv_sterilization(active)

                            # Broadcast UV status to all connected clients
                            await websocket.send_json({
                                "type": "uv_status",
                                "data": result
                            })

                            logger.info(f"💡 UV Sterilization: {'ON' if active else 'OFF'}")

                        except Exception as e:
                            logger.error(f"❌ UV toggle failed: {e}")
                            await websocket.send_json({
                                "type": "error",
                                "message": f"UV toggle failed: {str(e)}"
                            })

                    else:
                        await websocket.send_json({
                            "type": "error",
                            "data": {"message": f"Unknown command: {command}"}
                        })
                
                except WebSocketDisconnect:
                    break
                except Exception as e:
                    print(f"❌ Error processing command: {e}")
                    await websocket.send_json({
                        "type": "error",
                        "data": {"message": str(e)}
                    })
        
        async def send_video_frames():
            """Send video frames continuously while streaming"""
            while True:
                if streaming:
                    try:
                        # Get frame from camera
                        frame = video_stream.get_frame()
                        
                        if frame is not None:
                            # Add AI overlay if detection exists
                            frame = video_stream.add_ai_overlay(frame)
                            
                            # Encode frame as JPEG with lower quality for better FPS
                            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
                            
                            # Convert to base64
                            frame_base64 = base64.b64encode(buffer).decode('utf-8')
                            
                            # Send frame via WebSocket
                            await websocket.send_json({
                                "type": "video_frame",
                                "data": {
                                    "frame": frame_base64,
                                    "timestamp": datetime.now().isoformat()
                                }
                            })
                    except Exception as e:
                        print(f"❌ Error sending frame: {e}")
                
                await asyncio.sleep(0.033)  # ~30 FPS
        
        # Run both tasks concurrently
        await asyncio.gather(
            receive_commands(),
            send_video_frames()
        )
    
    except WebSocketDisconnect:
        print("📤 WebSocket client disconnected")
    except Exception as e:
        print(f"❌ WebSocket error: {e}")
    finally:
        if websocket in active_connections:
            active_connections.remove(websocket)
        video_stream.release_camera()
        print(f"🔌 Connection closed. Remaining connections: {len(active_connections)}")


# ============================================================================
# Application Lifecycle
# ============================================================================
@app.on_event("startup")
async def startup_event():
    """Initialize hardware and services on startup"""
    print("\n" + "="*60)
    print("🚀 Smart Oral Station Backend Starting...")
    print("="*60)
    print(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🖥️  Hardware Mode: {'Real' if GPIO_AVAILABLE else 'Simulation'}")
    print("="*60 + "\n")
    
    # Auto-detect and initialize camera
    video_stream.start_camera()


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    print("\n🛑 Shutting down Smart Oral Station Backend...")
    video_stream.release_camera()
    if GPIO_AVAILABLE:
        GPIO.cleanup()
    print("✅ Cleanup complete\n")


# ============================================================================
# Main Entry Point
# ============================================================================
if __name__ == "__main__":
    print("\n🏥 Smart Oral Station - Backend Server")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="0.0.0.0",  # Listen on all interfaces
        port=8000,
        log_level="info",
        reload=False  # Set to True for development
    )
