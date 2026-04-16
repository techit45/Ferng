"""
TFLite-based oral lesion detector for Raspberry Pi
Supports YOLOv8 models exported to TFLite format
"""

import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import logging
import time
from PIL import Image

# Import configuration
try:
    from config import CLOUD_API_URL, CLOUD_API_KEY, CONFIDENCE_THRESHOLD, IOU_THRESHOLD, INPUT_SIZE
except ImportError:
    CLOUD_API_URL = "https://predict-69e09e1105bbaeed652d-dproatj77a-as.a.run.app/predict"
    CLOUD_API_KEY = "ul_0fd5ac8b3d35fd1992e4618c92b504b78e4cb187"
    CONFIDENCE_THRESHOLD = 0.25
    IOU_THRESHOLD = 0.7
    INPUT_SIZE = 640

# Try to import OpenCV for NMS and image processing
try:
    import cv2
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False

try:
    import tflite_runtime.interpreter as tflite
    HAS_TFLITE = True
except ImportError:
    HAS_TFLITE = False

# Try to import Ultralytics YOLO
try:
    from ultralytics import YOLO
    HAS_ULTRALYTICS = True
except ImportError:
    HAS_ULTRALYTICS = False

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TFLiteDetector:
    """TFLite-based object detector for oral lesion detection"""

    # Class names for oral lesion detection (index must match Roboflow training order)
    CLASS_NAMES = [
        "Normal",          # 0
        "cancer_inner",    # 1
        "cancer_outer",    # 2
        "herpes_inner",    # 3
        "herpes_outer",    # 4
        "injury",          # 5
        "ulcer"            # 6
    ]

    # Severity levels with priority and colors
    SEVERITY_LEVELS = {
        "cancer_inner": {"level": 5, "color": (0, 0, 255), "priority": "CRITICAL"},      # Red
        "cancer_outer": {"level": 5, "color": (0, 0, 200), "priority": "CRITICAL"},      # Dark Red
        "ulcer": {"level": 3, "color": (0, 165, 255), "priority": "HIGH"},               # Orange
        "herpes_inner": {"level": 2, "color": (0, 255, 255), "priority": "MODERATE"},    # Yellow
        "herpes_outer": {"level": 2, "color": (0, 200, 200), "priority": "MODERATE"},    # Yellow-Green
        "injury": {"level": 1, "color": (255, 150, 0), "priority": "LOW"},               # Blue
        "Normal": {"level": 0, "color": (0, 255, 0), "priority": "NORMAL"}               # Green
    }

    # Class descriptions in Thai
    CLASS_DESCRIPTIONS = {
        "cancer_inner": "มะเร็งช่องปากด้านใน - ต้องรีบปรึกษาแพทย์ทันที",
        "cancer_outer": "มะเร็งช่องปากด้านนอก - ต้องรีบปรึกษาแพทย์ทันที",
        "ulcer": "แผลในปาก - ควรติดตามอาการ ถ้าไม่หายใน 2 สัปดาห์ให้พบแพทย์",
        "herpes_inner": "เริมในช่องปาก - โรคติดเชื้อไวรัส ควรพบแพทย์เพื่อรับยา",
        "herpes_outer": "เริมริมฝีปาก - โรคติดเชื้อไวรัส ควรพบแพทย์เพื่อรับยา",
        "injury": "บาดแผล/การบาดเจ็บ - สังเกตอาการ ควรหายใน 1-2 สัปดาห์",
        "Normal": "ไม่พบความผิดปกติ"
    }

    # Colors for visualization (BGR format) - kept for backward compatibility
    COLORS = {
        "cancer_inner": (0, 0, 255),      # Red
        "cancer_outer": (0, 100, 255),    # Orange-Red
        "ulcer": (0, 165, 255),           # Orange
        "herpes_inner": (0, 255, 255),    # Yellow
        "herpes_outer": (0, 255, 0),      # Green
        "injury": (255, 0, 0),            # Blue
        "Normal": (128, 128, 128)         # Gray
    }

    def __init__(
        self,
        model_path: str = "models/best.tflite",
        conf_threshold: float = 0.5,
        iou_threshold: float = 0.45,
        input_size: int = 640
    ):
        """
        Initialize TFLite detector

        Args:
            model_path: Path to TFLite model file
            conf_threshold: Confidence threshold for detections
            iou_threshold: IoU threshold for NMS
            input_size: Input image size (default 640x640)
        """
        if not HAS_TFLITE:
            raise ImportError("tflite-runtime not installed. Install with: pip install tflite-runtime")

        self.model_path = Path(model_path)
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.input_size = input_size

        logger.info("=" * 60)
        logger.info("🤖 Initializing TFLite Oral Lesion Detector")
        logger.info("=" * 60)
        logger.info(f"📁 Model path: {self.model_path}")
        logger.info(f"📊 Confidence threshold: {self.conf_threshold}")
        logger.info(f"🎯 IoU threshold: {self.iou_threshold}")
        logger.info(f"📐 Input size: {self.input_size}x{self.input_size}")

        # Check if model exists
        if not self.model_path.exists():
            raise FileNotFoundError(f"❌ TFLite model not found at {self.model_path}")

        logger.info(f"✅ Model file found ({self.model_path.stat().st_size / 1024 / 1024:.1f} MB)")

        # Load TFLite model
        try:
            logger.info("🔄 Loading TFLite interpreter...")
            self.interpreter = tflite.Interpreter(model_path=str(self.model_path))
            self.interpreter.allocate_tensors()

            # Get input and output details
            self.input_details = self.interpreter.get_input_details()[0]
            self.output_details = self.interpreter.get_output_details()[0]

            logger.info("✅ TFLite interpreter loaded successfully")
            logger.info(f"   Input shape: {self.input_details['shape']}")
            logger.info(f"   Output shape: {self.output_details['shape']}")
            logger.info(f"   Input dtype: {self.input_details['dtype']}")
            logger.info(f"   Output dtype: {self.output_details['dtype']}")

        except Exception as e:
            logger.error(f"❌ Failed to load TFLite model: {e}")
            raise

        logger.info("=" * 60)
        logger.info("🎉 TFLite Detector initialized successfully!")
        logger.info("=" * 60)

    def preprocess(self, image: np.ndarray) -> Tuple[np.ndarray, Tuple[float, float]]:
        """
        Preprocess image for TFLite model

        Args:
            image: Input image (BGR format from OpenCV or RGB from Pillow)

        Returns:
            Preprocessed image tensor and scale factors (scale_x, scale_y)
        """
        # Get original dimensions
        orig_height, orig_width = image.shape[:2]

        if HAS_OPENCV:
            # Use OpenCV for preprocessing
            resized = cv2.resize(image, (self.input_size, self.input_size))
            rgb_image = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        else:
            # Use Pillow for preprocessing
            # Convert numpy array to PIL Image
            if image.shape[2] == 3:  # BGR
                # Convert BGR to RGB
                rgb_array = image[:, :, ::-1]
            else:
                rgb_array = image

            pil_image = Image.fromarray(rgb_array.astype('uint8'))
            pil_image = pil_image.resize((self.input_size, self.input_size), Image.Resampling.BILINEAR)
            rgb_image = np.array(pil_image)

        # Normalize to [0, 1] and convert to float32
        normalized = rgb_image.astype(np.float32) / 255.0

        # Add batch dimension: [1, 640, 640, 3]
        input_tensor = np.expand_dims(normalized, axis=0)

        # Calculate scale factors for coordinate conversion (from 640x640 to original)
        scale_x = orig_width / self.input_size
        scale_y = orig_height / self.input_size

        logger.info(f"📊 DEBUG - Preprocess: original {orig_width}x{orig_height}, scale ({scale_x:.3f}, {scale_y:.3f})")

        return input_tensor, (scale_x, scale_y)

    def postprocess(
        self,
        output: np.ndarray,
        scales: Tuple[float, float],
        orig_width: int,
        orig_height: int
    ) -> List[Dict]:
        """
        Post-process TFLite model output

        Supports two formats:
        1. YOLOv8 standard: [1, num_classes+4, num_predictions] - needs transpose
        2. End2end format: [1, num_detections, 6] - [x1,y1,x2,y2,conf,class_id]

        Args:
            output: Raw model output
            scales: Scale factors (scale_x, scale_y) from preprocessing
            orig_width: Original image width
            orig_height: Original image height

        Returns:
            List of detections with boxes, scores, and class IDs
        """
        detections = []
        num_classes = len(self.CLASS_NAMES)
        scale_x, scale_y = scales

        # Detect output format
        if len(output.shape) == 3:
            batch, dim1, dim2 = output.shape
            logger.info(f"📊 DEBUG - Output shape: [{batch}, {dim1}, {dim2}]")

            # YOLOv8 standard format: [1, num_classes+4, num_predictions]
            # e.g., [1, 11, 8400] for 7 classes
            if dim1 == num_classes + 4:
                logger.info(f"📊 DEBUG - Detected YOLOv8 standard format [1, {dim1}, {dim2}]")
                predictions = self._process_yolov8_format(output, scale_x, scale_y, orig_width, orig_height)
            # Transposed YOLOv8 format: [1, num_predictions, num_classes+4]
            elif dim2 == num_classes + 4:
                logger.info(f"📊 DEBUG - Detected transposed YOLOv8 format [1, {dim1}, {dim2}]")
                predictions = self._process_yolov8_transposed_format(output, scale_x, scale_y, orig_width, orig_height)
            # End2end format: [1, num_detections, 6]
            elif dim2 == 6:
                logger.info(f"📊 DEBUG - Detected end2end format [1, {dim1}, 6]")
                predictions = self._process_end2end_format(output, scale_x, scale_y, orig_width, orig_height)
            else:
                logger.warning(f"⚠️ Unknown output format: {output.shape}")
                predictions = []
        else:
            logger.warning(f"⚠️ Unexpected output dimensions: {output.shape}")
            predictions = []

        # Create detection objects
        for pred in predictions:
            x1, y1, x2, y2, confidence, class_id = pred

            # Skip invalid boxes
            if x2 <= x1 or y2 <= y1:
                continue

            class_id = int(class_id)

            # Validate class ID
            if class_id < 0 or class_id >= num_classes:
                continue

            class_name = self.CLASS_NAMES[class_id]
            severity_info = self.SEVERITY_LEVELS.get(class_name, {
                "level": 0,
                "color": (128, 128, 128),
                "priority": "NORMAL"
            })

            detections.append({
                'bbox': [int(x1), int(y1), int(x2), int(y2)],
                'score': float(confidence),
                'class_id': class_id,
                'class_name': class_name,
                'class': class_name,
                'severity': severity_info['level'],
                'priority': severity_info['priority'],
                'color': severity_info['color'],
                'description': self.CLASS_DESCRIPTIONS.get(class_name, class_name)
            })

        # Apply Non-Maximum Suppression
        if len(detections) > 0:
            detections = self.nms(detections)

        logger.info(f"📊 DEBUG - Final detections after NMS: {len(detections)}")
        return detections

    def _process_yolov8_format(self, output: np.ndarray, scale_x: float, scale_y: float, orig_width: int, orig_height: int) -> List:
        """Process YOLOv8 standard format: [1, num_classes+4, num_predictions]"""
        predictions = []
        num_classes = len(self.CLASS_NAMES)

        # Shape: [1, 11, 8400] -> transpose to [8400, 11]
        data = output[0].T  # [num_predictions, num_classes+4]
        logger.info(f"📊 DEBUG - Transposed data shape: {data.shape}")

        # DEBUG: Find max confidence to understand if model is detecting anything
        max_conf = 0.0
        max_conf_class = -1
        total_above_01 = 0

        for row in data:
            # Format: [cx, cy, w, h, class_scores...]
            cx, cy, w, h = row[:4]
            class_scores = row[4:]

            # Get best class
            class_id = int(np.argmax(class_scores))
            confidence = float(class_scores[class_id])

            # Track max confidence
            if confidence > max_conf:
                max_conf = confidence
                max_conf_class = class_id
            if confidence > 0.1:
                total_above_01 += 1

            # Filter by confidence
            if confidence < self.conf_threshold:
                continue

            # Convert from center format to corner format and scale
            x1 = (cx - w / 2) * scale_x
            y1 = (cy - h / 2) * scale_y
            x2 = (cx + w / 2) * scale_x
            y2 = (cy + h / 2) * scale_y

            # Clip to boundaries
            x1 = max(0, min(x1, orig_width))
            y1 = max(0, min(y1, orig_height))
            x2 = max(0, min(x2, orig_width))
            y2 = max(0, min(y2, orig_height))

            predictions.append([x1, y1, x2, y2, confidence, class_id])

        logger.info(f"📊 DEBUG - Max confidence found: {max_conf:.4f} (class {max_conf_class})")
        logger.info(f"📊 DEBUG - Predictions above 0.1 conf: {total_above_01}")
        logger.info(f"📊 DEBUG - Predictions above threshold ({self.conf_threshold}): {len(predictions)}")
        return predictions

    def _process_yolov8_transposed_format(self, output: np.ndarray, scale_x: float, scale_y: float, orig_width: int, orig_height: int) -> List:
        """Process transposed YOLOv8 format: [1, num_predictions, num_classes+4]"""
        predictions = []
        num_classes = len(self.CLASS_NAMES)

        # Shape: [1, 8400, 11] -> [8400, 11]
        data = output[0]  # [num_predictions, num_classes+4]
        logger.info(f"📊 DEBUG - Data shape: {data.shape}")

        # DEBUG: Find max confidence
        max_conf = 0.0
        max_conf_class = -1
        total_above_01 = 0

        for row in data:
            # Format: [cx, cy, w, h, class_scores...]
            cx, cy, w, h = row[:4]
            class_scores = row[4:]

            # Get best class
            class_id = int(np.argmax(class_scores))
            confidence = float(class_scores[class_id])

            # Track max confidence
            if confidence > max_conf:
                max_conf = confidence
                max_conf_class = class_id
            if confidence > 0.1:
                total_above_01 += 1

            # Filter by confidence
            if confidence < self.conf_threshold:
                continue

            # Convert from center format to corner format and scale
            x1 = (cx - w / 2) * scale_x
            y1 = (cy - h / 2) * scale_y
            x2 = (cx + w / 2) * scale_x
            y2 = (cy + h / 2) * scale_y

            # Clip to boundaries
            x1 = max(0, min(x1, orig_width))
            y1 = max(0, min(y1, orig_height))
            x2 = max(0, min(x2, orig_width))
            y2 = max(0, min(y2, orig_height))

            predictions.append([x1, y1, x2, y2, confidence, class_id])

        logger.info(f"📊 DEBUG - Max confidence found: {max_conf:.4f} (class {max_conf_class})")
        logger.info(f"📊 DEBUG - Predictions above 0.1 conf: {total_above_01}")
        logger.info(f"📊 DEBUG - Predictions above threshold ({self.conf_threshold}): {len(predictions)}")
        return predictions

    def _process_end2end_format(self, output: np.ndarray, scale_x: float, scale_y: float, orig_width: int, orig_height: int) -> List:
        """Process end2end format: [1, num_detections, 6]"""
        predictions = []

        # Shape: [1, num_detections, 6]
        data = output[0]  # [num_detections, 6]

        for row in data:
            x1, y1, x2, y2, confidence, class_id = row

            # Filter by confidence
            if confidence < self.conf_threshold:
                continue

            # Scale coordinates
            x1 = x1 * scale_x
            y1 = y1 * scale_y
            x2 = x2 * scale_x
            y2 = y2 * scale_y

            # Clip to boundaries
            x1 = max(0, min(x1, orig_width))
            y1 = max(0, min(y1, orig_height))
            x2 = max(0, min(x2, orig_width))
            y2 = max(0, min(y2, orig_height))

            predictions.append([x1, y1, x2, y2, float(confidence), int(class_id)])

        logger.info(f"📊 DEBUG - Predictions before NMS: {len(predictions)}")
        return predictions

    def _compute_iou(self, box1: List[int], box2: List[int]) -> float:
        """Compute Intersection over Union of two boxes"""
        x1_min, y1_min, x1_max, y1_max = box1
        x2_min, y2_min, x2_max, y2_max = box2

        # Compute intersection
        inter_x_min = max(x1_min, x2_min)
        inter_y_min = max(y1_min, y2_min)
        inter_x_max = min(x1_max, x2_max)
        inter_y_max = min(y1_max, y2_max)

        if inter_x_max < inter_x_min or inter_y_max < inter_y_min:
            return 0.0

        inter_area = (inter_x_max - inter_x_min) * (inter_y_max - inter_y_min)

        # Compute union
        box1_area = (x1_max - x1_min) * (y1_max - y1_min)
        box2_area = (x2_max - x2_min) * (y2_max - y2_min)
        union_area = box1_area + box2_area - inter_area

        return inter_area / union_area if union_area > 0 else 0.0

    def nms(self, detections: List[Dict]) -> List[Dict]:
        """
        Apply Non-Maximum Suppression to remove overlapping boxes

        Args:
            detections: List of detections

        Returns:
            Filtered list of detections
        """
        if len(detections) == 0:
            return []

        if HAS_OPENCV:
            # Use OpenCV's fast NMS implementation
            boxes = np.array([d['bbox'] for d in detections])
            scores = np.array([d['score'] for d in detections])

            # Convert [x1, y1, x2, y2] to [x, y, w, h] for cv2.dnn.NMSBoxes
            boxes_xywh = boxes.copy()
            boxes_xywh[:, 2] = boxes[:, 2] - boxes[:, 0]  # width
            boxes_xywh[:, 3] = boxes[:, 3] - boxes[:, 1]  # height

            # Apply NMS
            indices = cv2.dnn.NMSBoxes(
                boxes_xywh.tolist(),
                scores.tolist(),
                self.conf_threshold,
                self.iou_threshold
            )

            # Filter detections
            if len(indices) > 0:
                indices = indices.flatten()
                return [detections[i] for i in indices]
            else:
                return []
        else:
            # Pure Python NMS implementation
            # Sort by confidence score (descending)
            detections = sorted(detections, key=lambda x: x['score'], reverse=True)

            keep = []
            while len(detections) > 0:
                # Take the detection with highest score
                current = detections.pop(0)
                keep.append(current)

                # Remove detections with high IoU with current detection
                detections = [
                    det for det in detections
                    if self._compute_iou(current['bbox'], det['bbox']) < self.iou_threshold
                ]

            return keep

    def detect(self, image: np.ndarray) -> List[Dict]:
        """
        Detect objects in image

        Args:
            image: Input image (BGR format)

        Returns:
            List of detections with boxes, scores, and class names
        """
        start_time = time.time()

        # Get original dimensions
        orig_height, orig_width = image.shape[:2]

        # Preprocess
        input_tensor, scales = self.preprocess(image)

        # Run inference
        self.interpreter.set_tensor(self.input_details['index'], input_tensor)
        self.interpreter.invoke()
        output = self.interpreter.get_tensor(self.output_details['index'])

        # DEBUG: Log output shape and sample values
        logger.info(f"📊 DEBUG - Raw output shape: {output.shape}")
        logger.info(f"📊 DEBUG - Output dtype: {output.dtype}")
        logger.info(f"📊 DEBUG - Output min: {output.min():.6f}, max: {output.max():.6f}")
        logger.info(f"📊 DEBUG - Output mean: {output.mean():.6f}, std: {output.std():.6f}")

        # Show sample data for format analysis
        if len(output.shape) == 3:
            batch, dim1, dim2 = output.shape
            logger.info(f"📊 DEBUG - Dimensions: batch={batch}, dim1={dim1}, dim2={dim2}")
            # Show first row/column to understand format
            logger.info(f"📊 DEBUG - First row [0,0,:5]: {output[0, 0, :5]}")
            logger.info(f"📊 DEBUG - First col [0,:5,0]: {output[0, :5, 0]}")

        # Post-process
        detections = self.postprocess(output, scales, orig_width, orig_height)

        inference_time = (time.time() - start_time) * 1000

        logger.info(f"🔍 Detected {len(detections)} objects in {inference_time:.1f}ms")
        for det in detections:
            logger.info(f"   {det['class_name']}: {det['score']:.2%} at {det['bbox']}")

        return detections

    def detect_multi_angle(self, images: List[np.ndarray]) -> Dict:
        """
        Detect lesions in multiple images (4 angles)

        Args:
            images: List of 4 BGR images (front, left, right, palate)

        Returns:
            Combined detection results with statistics
        """
        angle_names = ["Front", "Left Cheek", "Right Cheek", "Palate/Tongue"]
        all_detections = []
        angle_results = []

        logger.info(f"🔍 Analyzing {len(images)} images...")

        for idx, image in enumerate(images):
            angle_name = angle_names[idx] if idx < len(angle_names) else f"Angle {idx+1}"
            logger.info(f"   Analyzing {angle_name}...")

            detections = self.detect(image)

            angle_result = {
                "angle": angle_name,
                "angle_index": idx,
                "detections": detections,
                "detection_count": len(detections)
            }

            angle_results.append(angle_result)
            all_detections.extend(detections)

        # Calculate statistics
        severity_stats = self._calculate_severity_stats(all_detections)
        risk_assessment = self._assess_risk(all_detections)

        result = {
            "detected": len(all_detections) > 0,
            "total_detections": len(all_detections),
            "angle_results": angle_results,
            "severity_stats": severity_stats,
            "risk_assessment": risk_assessment,
            "model_version": "TFLite YOLOv8",
            "confidence_threshold": self.conf_threshold
        }

        logger.info(f"✅ Detection complete: {len(all_detections)} total findings")
        logger.info(f"   Risk Level: {risk_assessment['risk_level']}")

        return result

    def _calculate_severity_stats(self, detections: List[Dict]) -> Dict:
        """Calculate severity statistics from detections"""
        if not detections:
            return {
                "critical_count": 0,
                "high_count": 0,
                "moderate_count": 0,
                "low_count": 0,
                "normal_count": 0,
                "class_distribution": {}
            }

        critical_count = sum(1 for d in detections if d.get("priority") == "CRITICAL")
        high_count = sum(1 for d in detections if d.get("priority") == "HIGH")
        moderate_count = sum(1 for d in detections if d.get("priority") == "MODERATE")
        low_count = sum(1 for d in detections if d.get("priority") == "LOW")
        normal_count = sum(1 for d in detections if d.get("priority") == "NORMAL")

        # Count by class
        class_distribution = {}
        for detection in detections:
            class_name = detection.get("class", "Unknown")
            class_distribution[class_name] = class_distribution.get(class_name, 0) + 1

        return {
            "critical_count": critical_count,
            "high_count": high_count,
            "moderate_count": moderate_count,
            "low_count": low_count,
            "normal_count": normal_count,
            "class_distribution": class_distribution
        }

    def _assess_risk(self, detections: List[Dict]) -> Dict:
        """Assess overall risk based on detections"""
        if not detections:
            return {
                "risk_level": "Low",
                "risk_score": 0,
                "recommendation": "ไม่พบความผิดปกติ - สุขภาพช่องปากดีมาก"
            }

        # Calculate risk score based on severity
        max_severity = max((d.get("severity", 0) for d in detections), default=0)
        avg_severity = sum(d.get("severity", 0) for d in detections) / len(detections)

        # Check for critical conditions
        has_cancer = any("cancer" in d.get("class", "").lower() for d in detections)
        has_ulcer = any("ulcer" in d.get("class", "").lower() for d in detections)

        # Determine risk level
        if has_cancer or max_severity >= 5:
            risk_level = "High"
            risk_score = 85 + min(len(detections) * 3, 15)
            recommendation = "⚠️ พบความผิดปกติร้ายแรง - กรุณาพบแพทย์ทันที เพื่อตรวจชิ้นเนื้อ (Biopsy)"
        elif has_ulcer or max_severity >= 3:
            risk_level = "Medium"
            risk_score = 50 + min(len(detections) * 5, 30)
            recommendation = "พบความผิดปกติปานกลาง - แนะนำให้พบแพทย์เพื่อประเมินและติดตามอาการ"
        elif max_severity >= 2:
            risk_level = "Medium"
            risk_score = 30 + min(len(detections) * 4, 25)
            recommendation = "พบความผิดปกติเล็กน้อย - ควรติดตามอาการ หากไม่ดีขึ้นภายใน 2 สัปดาห์ให้พบแพทย์"
        else:
            risk_level = "Low"
            risk_score = 10 + min(len(detections) * 5, 20)
            recommendation = "พบความผิดปกติเล็กน้อย - สังเกตอาการต่อไป"

        return {
            "risk_level": risk_level,
            "risk_score": min(risk_score, 100),
            "recommendation": recommendation,
            "max_severity": max_severity,
            "avg_severity": round(avg_severity, 2),
            "total_findings": len(detections)
        }

    def draw_detections(
        self,
        image: np.ndarray,
        detections: List[Dict],
        show_labels: bool = True,
        thickness: int = 2
    ) -> np.ndarray:
        """
        Draw detection boxes and labels on image (requires OpenCV)

        Args:
            image: Input image (BGR format)
            detections: List of detections
            show_labels: Whether to show class labels
            thickness: Box line thickness

        Returns:
            Image with drawn detections
        """
        if not HAS_OPENCV:
            logger.warning("OpenCV not available, skipping drawing")
            return image

        result_image = image.copy()

        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            class_name = det['class_name']
            score = det['score']

            # Get color for this class
            color = self.COLORS.get(class_name, (255, 255, 255))

            # Draw bounding box
            cv2.rectangle(result_image, (x1, y1), (x2, y2), color, thickness)

            # Draw label
            if show_labels:
                label = f"{class_name}: {score:.2%}"

                # Calculate label size
                (label_width, label_height), baseline = cv2.getTextSize(
                    label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
                )

                # Draw label background
                cv2.rectangle(
                    result_image,
                    (x1, y1 - label_height - baseline - 5),
                    (x1 + label_width, y1),
                    color,
                    -1
                )

                # Draw label text
                cv2.putText(
                    result_image,
                    label,
                    (x1, y1 - baseline - 2),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    1
                )

        return result_image


class OpenCVDNNDetector:
    """OpenCV DNN-based detector using ONNX model as fallback"""

    # Same class definitions as TFLiteDetector
    CLASS_NAMES = TFLiteDetector.CLASS_NAMES
    SEVERITY_LEVELS = TFLiteDetector.SEVERITY_LEVELS
    CLASS_DESCRIPTIONS = TFLiteDetector.CLASS_DESCRIPTIONS
    COLORS = TFLiteDetector.COLORS

    def __init__(
        self,
        model_path: str = "models/best.onnx",
        conf_threshold: float = 0.5,
        iou_threshold: float = 0.45,
        input_size: int = 640
    ):
        """Initialize OpenCV DNN detector with ONNX model"""
        if not HAS_OPENCV:
            raise ImportError("OpenCV is required for DNN detector")

        self.model_path = Path(model_path)
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.input_size = input_size

        logger.info("=" * 60)
        logger.info("🤖 Initializing OpenCV DNN Detector (ONNX)")
        logger.info("=" * 60)
        logger.info(f"📁 Model path: {self.model_path}")

        if not self.model_path.exists():
            raise FileNotFoundError(f"ONNX model not found at {self.model_path}")

        logger.info(f"✅ Model file found ({self.model_path.stat().st_size / 1024 / 1024:.1f} MB)")

        # Load ONNX model with OpenCV DNN
        try:
            self.net = cv2.dnn.readNetFromONNX(str(self.model_path))
            logger.info("✅ ONNX model loaded with OpenCV DNN")
        except Exception as e:
            logger.error(f"❌ Failed to load ONNX model: {e}")
            raise

        logger.info("=" * 60)
        logger.info("🎉 OpenCV DNN Detector initialized!")
        logger.info("=" * 60)

    def detect(self, image: np.ndarray) -> List[Dict]:
        """Detect objects in image using OpenCV DNN"""
        start_time = time.time()
        orig_height, orig_width = image.shape[:2]

        # Preprocess: create blob
        blob = cv2.dnn.blobFromImage(
            image,
            scalefactor=1/255.0,
            size=(self.input_size, self.input_size),
            swapRB=True,
            crop=False
        )

        # Run inference
        self.net.setInput(blob)
        outputs = self.net.forward()

        # Calculate scale factors
        scale_x = orig_width / self.input_size
        scale_y = orig_height / self.input_size

        # Post-process
        detections = self._postprocess(outputs, scale_x, scale_y, orig_width, orig_height)

        inference_time = (time.time() - start_time) * 1000
        logger.info(f"🔍 Detected {len(detections)} objects in {inference_time:.1f}ms")

        return detections

    def _postprocess(self, outputs: np.ndarray, scale_x: float, scale_y: float,
                     orig_width: int, orig_height: int) -> List[Dict]:
        """Post-process ONNX model output"""
        detections = []
        num_classes = len(self.CLASS_NAMES)

        # Output shape: [1, 84, 8400] or [1, 8400, 84] for standard YOLO
        # or [1, num_classes+4, num_predictions]
        logger.info(f"📊 DEBUG - DNN output shape: {outputs.shape}")

        if len(outputs.shape) == 3:
            batch, dim1, dim2 = outputs.shape

            # Determine format and transpose if needed
            if dim1 == num_classes + 4:
                # Shape: [1, 11, N] -> transpose to [N, 11]
                data = outputs[0].T
            elif dim2 == num_classes + 4:
                # Shape: [1, N, 11]
                data = outputs[0]
            else:
                logger.warning(f"⚠️ Unknown DNN output format: {outputs.shape}")
                return []

            logger.info(f"📊 DEBUG - Processing {data.shape[0]} predictions")

            # Track max confidence for debugging
            max_conf = 0.0
            max_conf_class = -1

            for row in data:
                cx, cy, w, h = row[:4]
                class_scores = row[4:4+num_classes]

                class_id = int(np.argmax(class_scores))
                confidence = float(class_scores[class_id])

                if confidence > max_conf:
                    max_conf = confidence
                    max_conf_class = class_id

                if confidence < self.conf_threshold:
                    continue

                # Convert to corner format and scale
                x1 = int((cx - w / 2) * scale_x)
                y1 = int((cy - h / 2) * scale_y)
                x2 = int((cx + w / 2) * scale_x)
                y2 = int((cy + h / 2) * scale_y)

                # Clip to boundaries
                x1 = max(0, min(x1, orig_width))
                y1 = max(0, min(y1, orig_height))
                x2 = max(0, min(x2, orig_width))
                y2 = max(0, min(y2, orig_height))

                if x2 <= x1 or y2 <= y1:
                    continue

                class_name = self.CLASS_NAMES[class_id] if class_id < len(self.CLASS_NAMES) else "Unknown"
                severity_info = self.SEVERITY_LEVELS.get(class_name, {
                    "level": 0, "color": (128, 128, 128), "priority": "NORMAL"
                })

                detections.append({
                    'bbox': [x1, y1, x2, y2],
                    'score': confidence,
                    'class_id': class_id,
                    'class_name': class_name,
                    'class': class_name,
                    'severity': severity_info['level'],
                    'priority': severity_info['priority'],
                    'color': severity_info['color'],
                    'description': self.CLASS_DESCRIPTIONS.get(class_name, class_name)
                })

            logger.info(f"📊 DEBUG - Max confidence: {max_conf:.4f} (class {max_conf_class})")
            logger.info(f"📊 DEBUG - Detections above threshold: {len(detections)}")

        # Apply NMS
        if len(detections) > 0:
            detections = self._nms(detections)

        return detections

    def _nms(self, detections: List[Dict]) -> List[Dict]:
        """Apply Non-Maximum Suppression"""
        if len(detections) == 0:
            return []

        boxes = np.array([d['bbox'] for d in detections])
        scores = np.array([d['score'] for d in detections])

        # Convert to xywh for NMS
        boxes_xywh = boxes.copy()
        boxes_xywh[:, 2] = boxes[:, 2] - boxes[:, 0]
        boxes_xywh[:, 3] = boxes[:, 3] - boxes[:, 1]

        indices = cv2.dnn.NMSBoxes(
            boxes_xywh.tolist(),
            scores.tolist(),
            self.conf_threshold,
            self.iou_threshold
        )

        if len(indices) > 0:
            indices = indices.flatten()
            return [detections[i] for i in indices]
        return []

    def detect_multi_angle(self, images: List[np.ndarray]) -> Dict:
        """Detect lesions in multiple images (4 angles)"""
        angle_names = ["Front", "Left Cheek", "Right Cheek", "Palate/Tongue"]
        all_detections = []
        angle_results = []

        logger.info(f"🔍 Analyzing {len(images)} images with OpenCV DNN...")

        for idx, image in enumerate(images):
            angle_name = angle_names[idx] if idx < len(angle_names) else f"Angle {idx+1}"
            logger.info(f"   Analyzing {angle_name}...")

            detections = self.detect(image)

            angle_result = {
                "angle": angle_name,
                "angle_index": idx,
                "detections": detections,
                "detection_count": len(detections)
            }

            angle_results.append(angle_result)
            all_detections.extend(detections)

        # Calculate statistics (reuse from TFLiteDetector)
        severity_stats = self._calculate_severity_stats(all_detections)
        risk_assessment = self._assess_risk(all_detections)

        result = {
            "detected": len(all_detections) > 0,
            "total_detections": len(all_detections),
            "angle_results": angle_results,
            "severity_stats": severity_stats,
            "risk_assessment": risk_assessment,
            "model_version": "OpenCV DNN (ONNX)",
            "confidence_threshold": self.conf_threshold
        }

        logger.info(f"✅ Detection complete: {len(all_detections)} total findings")
        return result

    def _calculate_severity_stats(self, detections: List[Dict]) -> Dict:
        """Calculate severity statistics"""
        if not detections:
            return {
                "critical_count": 0, "high_count": 0, "moderate_count": 0,
                "low_count": 0, "normal_count": 0, "class_distribution": {}
            }

        stats = {
            "critical_count": sum(1 for d in detections if d.get("priority") == "CRITICAL"),
            "high_count": sum(1 for d in detections if d.get("priority") == "HIGH"),
            "moderate_count": sum(1 for d in detections if d.get("priority") == "MODERATE"),
            "low_count": sum(1 for d in detections if d.get("priority") == "LOW"),
            "normal_count": sum(1 for d in detections if d.get("priority") == "NORMAL"),
            "class_distribution": {}
        }

        for det in detections:
            class_name = det.get("class", "Unknown")
            stats["class_distribution"][class_name] = stats["class_distribution"].get(class_name, 0) + 1

        return stats

    def _assess_risk(self, detections: List[Dict]) -> Dict:
        """Assess overall risk"""
        if not detections:
            return {
                "risk_level": "Low",
                "risk_score": 0,
                "recommendation": "ไม่พบความผิดปกติ - สุขภาพช่องปากดีมาก"
            }

        max_severity = max((d.get("severity", 0) for d in detections), default=0)
        avg_severity = sum(d.get("severity", 0) for d in detections) / len(detections)

        has_cancer = any("cancer" in d.get("class", "").lower() for d in detections)
        has_ulcer = any("ulcer" in d.get("class", "").lower() for d in detections)

        if has_cancer or max_severity >= 5:
            return {
                "risk_level": "High",
                "risk_score": 85 + min(len(detections) * 3, 15),
                "recommendation": "⚠️ พบความผิดปกติร้ายแรง - กรุณาพบแพทย์ทันที",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }
        elif has_ulcer or max_severity >= 3:
            return {
                "risk_level": "Medium",
                "risk_score": 50 + min(len(detections) * 5, 30),
                "recommendation": "พบความผิดปกติปานกลาง - แนะนำให้พบแพทย์",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }
        else:
            return {
                "risk_level": "Low",
                "risk_score": 10 + min(len(detections) * 5, 20),
                "recommendation": "พบความผิดปกติเล็กน้อย - สังเกตอาการต่อไป",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }


class CloudAPIDetector:
    """Cloud API-based detector using deployed model"""

    CLASS_NAMES = TFLiteDetector.CLASS_NAMES
    SEVERITY_LEVELS = TFLiteDetector.SEVERITY_LEVELS
    CLASS_DESCRIPTIONS = TFLiteDetector.CLASS_DESCRIPTIONS
    COLORS = TFLiteDetector.COLORS

    def __init__(
        self,
        api_url: str = None,
        api_key: str = None,
        conf_threshold: float = None,
        iou_threshold: float = None,
        input_size: int = None,
        **kwargs
    ):
        """Initialize Cloud API detector"""
        import requests
        self.requests = requests

        self.api_url = api_url or CLOUD_API_URL
        self.api_key = api_key or CLOUD_API_KEY
        self.conf_threshold = conf_threshold if conf_threshold is not None else CONFIDENCE_THRESHOLD
        self.iou_threshold = iou_threshold if iou_threshold is not None else IOU_THRESHOLD
        self.input_size = input_size if input_size is not None else INPUT_SIZE

        logger.info("=" * 60)
        logger.info("☁️ Initializing Cloud API Detector")
        logger.info("=" * 60)
        logger.info(f"📡 API URL: {self.api_url}")
        logger.info(f"📊 Confidence threshold: {self.conf_threshold}")
        logger.info(f"🎯 IoU threshold: {self.iou_threshold}")
        logger.info("=" * 60)

    def detect(self, image: np.ndarray) -> List[Dict]:
        """Detect objects using Cloud API"""
        start_time = time.time()
        orig_height, orig_width = image.shape[:2]

        try:
            # Preprocess image to match training data quality
            image = self._preprocess_image(image)

            # Encode image to JPEG bytes
            _, img_encoded = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 95])
            img_bytes = img_encoded.tobytes()

            # Prepare request
            headers = {"Authorization": f"Bearer {self.api_key}"}
            data = {
                "conf": self.conf_threshold,
                "iou": self.iou_threshold,
                "imgsz": self.input_size
            }
            files = {"file": ("image.jpg", img_bytes, "image/jpeg")}

            # Send request
            response = self.requests.post(
                self.api_url,
                headers=headers,
                data=data,
                files=files,
                timeout=30
            )

            if response.status_code != 200:
                logger.error(f"❌ API error: {response.status_code} - {response.text}")
                return []

            result = response.json()
            logger.info(f"📡 API response received")
            logger.info(f"📊 DEBUG - API response keys: {list(result.keys())}")
            logger.info(f"📊 DEBUG - Full API response: {result}")

            # Parse detections from API response
            detections = self._parse_api_response(result, orig_width, orig_height)

            inference_time = (time.time() - start_time) * 1000
            logger.info(f"☁️ Cloud API detected {len(detections)} objects in {inference_time:.1f}ms")

            return detections

        except Exception as e:
            logger.error(f"❌ Cloud API detection failed: {e}")
            import traceback
            traceback.print_exc()
            return []

    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """Preprocess camera image to match training data quality using Quality Bridge"""
        try:
            from image_quality_bridge import assess_image_quality, enhance_for_detection
            quality_report = assess_image_quality(image)
            enhanced = enhance_for_detection(image, strategy="auto", quality_report=quality_report)
            return enhanced
        except ImportError:
            logger.warning("⚠️ image_quality_bridge not available, using basic CLAHE")
            # Fallback to basic CLAHE
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            l = clahe.apply(l)
            image = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
            return image

    def detect_with_bridge(self, image: np.ndarray, max_variants: int = 3) -> List[Dict]:
        """
        Multi-pass detection ผ่าน Quality Bridge
        สร้างหลาย variant ของภาพ รัน detect ทุก variant แล้วรวมผล
        ช่วยเพิ่มโอกาสตรวจจับรอยโรคจากภาพคุณภาพต่ำ
        
        Args:
            image: BGR image
            max_variants: จำนวน variant สูงสุด
            
        Returns:
            Merged detections list
        """
        try:
            from image_quality_bridge import bridge_and_detect
            detections, quality_report = bridge_and_detect(
                image, self,
                use_multi_pass=True,
                max_variants=max_variants
            )
            return detections
        except ImportError:
            logger.warning("⚠️ image_quality_bridge not available, using single-pass detect")
            return self.detect(image)

    def _parse_api_response(self, result: dict, orig_width: int, orig_height: int) -> List[Dict]:
        """Parse API response to detection format"""
        detections = []

        # Handle Ultralytics API format: images[0]['results']
        predictions = []
        if 'images' in result and isinstance(result['images'], list) and len(result['images']) > 0:
            predictions = result['images'][0].get('results', [])
            logger.info(f"📊 DEBUG - Found Ultralytics format with {len(predictions)} results")
        else:
            # Fallback to other formats
            predictions = result.get('predictions', result.get('results', []))
            logger.info(f"📊 DEBUG - Using fallback format")

        logger.info(f"📊 DEBUG - Total predictions: {len(predictions) if isinstance(predictions, list) else 0}")

        if isinstance(predictions, list):
            for pred in predictions:
                # Handle Ultralytics format: box dict with x1, y1, x2, y2
                if 'box' in pred:
                    box = pred['box']
                    x1_raw = float(box.get('x1', 0))
                    y1_raw = float(box.get('y1', 0))
                    x2_raw = float(box.get('x2', 0))
                    y2_raw = float(box.get('y2', 0))
                    # Detect normalized coordinates (0-1 range) and convert to pixels
                    if max(x1_raw, y1_raw, x2_raw, y2_raw) <= 1.0:
                        x1 = int(x1_raw * orig_width)
                        y1 = int(y1_raw * orig_height)
                        x2 = int(x2_raw * orig_width)
                        y2 = int(y2_raw * orig_height)
                    else:
                        x1 = int(x1_raw)
                        y1 = int(y1_raw)
                        x2 = int(x2_raw)
                        y2 = int(y2_raw)
                    confidence = pred.get('confidence', 0)
                    class_name = pred.get('name', pred.get('class', 'Unknown'))
                else:
                    # Try different field names for other formats
                    x = pred.get('x', pred.get('xmin', 0))
                    y = pred.get('y', pred.get('ymin', 0))
                    width = pred.get('width', pred.get('w', 0))
                    height = pred.get('height', pred.get('h', 0))
                    confidence = pred.get('confidence', pred.get('score', pred.get('conf', 0)))
                    class_name = pred.get('class', pred.get('class_name', pred.get('label', 'Unknown')))

                    # Handle center-based coordinates
                    if 'xmin' not in pred and width > 0:
                        x1 = int(x - width / 2)
                        y1 = int(y - height / 2)
                        x2 = int(x + width / 2)
                        y2 = int(y + height / 2)
                    else:
                        x1 = int(pred.get('xmin', x))
                        y1 = int(pred.get('ymin', y))
                        x2 = int(pred.get('xmax', x + width))
                        y2 = int(pred.get('ymax', y + height))

                # Clip to image bounds
                x1 = max(0, min(x1, orig_width))
                y1 = max(0, min(y1, orig_height))
                x2 = max(0, min(x2, orig_width))
                y2 = max(0, min(y2, orig_height))

                if x2 <= x1 or y2 <= y1:
                    continue

                # Map class name to our class list
                class_id = self._get_class_id(class_name)
                mapped_class_name = self.CLASS_NAMES[class_id] if class_id < len(self.CLASS_NAMES) else class_name

                severity_info = self.SEVERITY_LEVELS.get(mapped_class_name, {
                    "level": 0, "color": (128, 128, 128), "priority": "NORMAL"
                })

                detections.append({
                    'bbox': [x1, y1, x2, y2],
                    'score': float(confidence),
                    'class_id': class_id,
                    'class_name': mapped_class_name,
                    'class': mapped_class_name,
                    'severity': severity_info['level'],
                    'priority': severity_info['priority'],
                    'color': severity_info['color'],
                    'description': self.CLASS_DESCRIPTIONS.get(mapped_class_name, mapped_class_name)
                })

        return detections

    def _get_class_id(self, class_name: str) -> int:
        """Get class ID from class name"""
        class_name_lower = class_name.lower().replace(' ', '_').replace('-', '_')

        for idx, name in enumerate(self.CLASS_NAMES):
            if name.lower() == class_name_lower or class_name_lower in name.lower():
                return idx

        # Try partial match
        for idx, name in enumerate(self.CLASS_NAMES):
            if any(part in class_name_lower for part in name.lower().split('_')):
                return idx

        return len(self.CLASS_NAMES) - 1  # Default to last class (Normal)

    def detect_multi_angle(self, images: List[np.ndarray]) -> Dict:
        """Detect lesions in multiple images using Cloud API with Quality Bridge"""
        try:
            from image_quality_bridge import bridge_and_detect_multi_angle
            logger.info(f"☁️ Cloud API: Using Quality Bridge for {len(images)} images...")
            return bridge_and_detect_multi_angle(
                images, self,
                use_multi_pass=True,
                max_variants=3
            )
        except ImportError:
            logger.warning("⚠️ Quality Bridge not available, using standard multi-angle detection")
            return self._detect_multi_angle_standard(images)

    def _detect_multi_angle_standard(self, images: List[np.ndarray]) -> Dict:
        """Standard multi-angle detection (fallback without Quality Bridge)"""
        angle_names = ["Front", "Left Cheek", "Right Cheek", "Palate/Tongue"]
        all_detections = []
        angle_results = []

        logger.info(f"☁️ Cloud API: Analyzing {len(images)} images (standard mode)...")

        for idx, image in enumerate(images):
            angle_name = angle_names[idx] if idx < len(angle_names) else f"Angle {idx+1}"
            logger.info(f"   ☁️ Processing {angle_name}...")

            detections = self.detect(image)

            angle_result = {
                "angle": angle_name,
                "angle_index": idx,
                "detections": detections,
                "detection_count": len(detections)
            }

            angle_results.append(angle_result)
            all_detections.extend(detections)

        # Calculate statistics
        severity_stats = self._calculate_severity_stats(all_detections)
        risk_assessment = self._assess_risk(all_detections)

        result = {
            "detected": len(all_detections) > 0,
            "total_detections": len(all_detections),
            "angle_results": angle_results,
            "severity_stats": severity_stats,
            "risk_assessment": risk_assessment,
            "model_version": "Cloud API Detector",
            "confidence_threshold": self.conf_threshold
        }

        logger.info(f"☁️ Cloud API: Total {len(all_detections)} detections across all angles")
        return result

    def _calculate_severity_stats(self, detections: List[Dict]) -> Dict:
        """Calculate severity statistics"""
        if not detections:
            return {
                "critical_count": 0, "high_count": 0, "moderate_count": 0,
                "low_count": 0, "normal_count": 0, "class_distribution": {}
            }

        stats = {
            "critical_count": sum(1 for d in detections if d.get("priority") == "CRITICAL"),
            "high_count": sum(1 for d in detections if d.get("priority") == "HIGH"),
            "moderate_count": sum(1 for d in detections if d.get("priority") == "MODERATE"),
            "low_count": sum(1 for d in detections if d.get("priority") == "LOW"),
            "normal_count": sum(1 for d in detections if d.get("priority") == "NORMAL"),
            "class_distribution": {}
        }

        for det in detections:
            class_name = det.get("class", "Unknown")
            stats["class_distribution"][class_name] = stats["class_distribution"].get(class_name, 0) + 1

        return stats

    def _assess_risk(self, detections: List[Dict]) -> Dict:
        """Assess overall risk"""
        if not detections:
            return {
                "risk_level": "Low",
                "risk_score": 0,
                "recommendation": "ไม่พบความผิดปกติ - สุขภาพช่องปากดีมาก"
            }

        max_severity = max((d.get("severity", 0) for d in detections), default=0)
        avg_severity = sum(d.get("severity", 0) for d in detections) / len(detections)

        has_cancer = any("cancer" in d.get("class", "").lower() for d in detections)
        has_ulcer = any("ulcer" in d.get("class", "").lower() for d in detections)

        if has_cancer or max_severity >= 5:
            return {
                "risk_level": "High",
                "risk_score": 85 + min(len(detections) * 3, 15),
                "recommendation": "⚠️ พบความผิดปกติร้ายแรง - กรุณาพบแพทย์ทันที",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }
        elif has_ulcer or max_severity >= 3:
            return {
                "risk_level": "Medium",
                "risk_score": 50 + min(len(detections) * 5, 30),
                "recommendation": "พบความผิดปกติปานกลาง - แนะนำให้พบแพทย์",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }
        else:
            return {
                "risk_level": "Low",
                "risk_score": 10 + min(len(detections) * 5, 20),
                "recommendation": "พบความผิดปกติเล็กน้อย - สังเกตอาการต่อไป",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }


class MockDetector:
    """Mock detector for testing when no real model is available"""

    CLASS_NAMES = TFLiteDetector.CLASS_NAMES
    SEVERITY_LEVELS = TFLiteDetector.SEVERITY_LEVELS
    CLASS_DESCRIPTIONS = TFLiteDetector.CLASS_DESCRIPTIONS
    COLORS = TFLiteDetector.COLORS

    def __init__(self, conf_threshold: float = 0.5, **kwargs):
        self.conf_threshold = conf_threshold
        logger.info("=" * 60)
        logger.info("🎭 Initializing MOCK Detector")
        logger.info("=" * 60)
        logger.info("⚠️ This detector generates random detections for testing")
        logger.info("⚠️ Install tflite-runtime for real detection")
        logger.info("=" * 60)

    def detect(self, image: np.ndarray) -> List[Dict]:
        """Generate mock detections"""
        import random

        orig_height, orig_width = image.shape[:2]
        detections = []

        # 40% chance of finding something
        if random.random() < 0.4:
            # Generate 1-2 random detections
            num_detections = random.randint(1, 2)

            for _ in range(num_detections):
                # Random class (weighted toward less severe)
                weights = [0.05, 0.05, 0.25, 0.15, 0.15, 0.20, 0.15]
                class_id = random.choices(range(len(self.CLASS_NAMES)), weights=weights)[0]
                class_name = self.CLASS_NAMES[class_id]

                # Random bounding box
                x1 = random.randint(50, orig_width - 150)
                y1 = random.randint(50, orig_height - 150)
                w = random.randint(80, 150)
                h = random.randint(60, 120)
                x2 = min(x1 + w, orig_width)
                y2 = min(y1 + h, orig_height)

                # Random confidence
                confidence = random.uniform(0.55, 0.95)

                severity_info = self.SEVERITY_LEVELS.get(class_name, {
                    "level": 0, "color": (128, 128, 128), "priority": "NORMAL"
                })

                detections.append({
                    'bbox': [x1, y1, x2, y2],
                    'score': round(confidence, 3),
                    'class_id': class_id,
                    'class_name': class_name,
                    'class': class_name,
                    'severity': severity_info['level'],
                    'priority': severity_info['priority'],
                    'color': severity_info['color'],
                    'description': self.CLASS_DESCRIPTIONS.get(class_name, class_name)
                })

        logger.info(f"🎭 MOCK: Generated {len(detections)} fake detections")
        return detections

    def detect_multi_angle(self, images: List[np.ndarray]) -> Dict:
        """Generate mock multi-angle detection results"""
        angle_names = ["Front", "Left Cheek", "Right Cheek", "Palate/Tongue"]
        all_detections = []
        angle_results = []

        logger.info(f"🎭 MOCK: Analyzing {len(images)} images...")

        for idx, image in enumerate(images):
            angle_name = angle_names[idx] if idx < len(angle_names) else f"Angle {idx+1}"
            logger.info(f"   🎭 MOCK: Processing {angle_name}...")

            detections = self.detect(image)

            angle_result = {
                "angle": angle_name,
                "angle_index": idx,
                "detections": detections,
                "detection_count": len(detections)
            }

            angle_results.append(angle_result)
            all_detections.extend(detections)

        # Calculate statistics
        severity_stats = self._calculate_severity_stats(all_detections)
        risk_assessment = self._assess_risk(all_detections)

        result = {
            "detected": len(all_detections) > 0,
            "total_detections": len(all_detections),
            "angle_results": angle_results,
            "severity_stats": severity_stats,
            "risk_assessment": risk_assessment,
            "model_version": "MOCK Detector v1.0",
            "confidence_threshold": self.conf_threshold
        }

        logger.info(f"🎭 MOCK: Total {len(all_detections)} detections across all angles")
        return result

    def _calculate_severity_stats(self, detections: List[Dict]) -> Dict:
        """Calculate severity statistics"""
        if not detections:
            return {
                "critical_count": 0, "high_count": 0, "moderate_count": 0,
                "low_count": 0, "normal_count": 0, "class_distribution": {}
            }

        stats = {
            "critical_count": sum(1 for d in detections if d.get("priority") == "CRITICAL"),
            "high_count": sum(1 for d in detections if d.get("priority") == "HIGH"),
            "moderate_count": sum(1 for d in detections if d.get("priority") == "MODERATE"),
            "low_count": sum(1 for d in detections if d.get("priority") == "LOW"),
            "normal_count": sum(1 for d in detections if d.get("priority") == "NORMAL"),
            "class_distribution": {}
        }

        for det in detections:
            class_name = det.get("class", "Unknown")
            stats["class_distribution"][class_name] = stats["class_distribution"].get(class_name, 0) + 1

        return stats

    def _assess_risk(self, detections: List[Dict]) -> Dict:
        """Assess overall risk"""
        if not detections:
            return {
                "risk_level": "Low",
                "risk_score": 0,
                "recommendation": "ไม่พบความผิดปกติ - สุขภาพช่องปากดีมาก"
            }

        max_severity = max((d.get("severity", 0) for d in detections), default=0)
        avg_severity = sum(d.get("severity", 0) for d in detections) / len(detections)

        has_cancer = any("cancer" in d.get("class", "").lower() for d in detections)
        has_ulcer = any("ulcer" in d.get("class", "").lower() for d in detections)

        if has_cancer or max_severity >= 5:
            return {
                "risk_level": "High",
                "risk_score": 85 + min(len(detections) * 3, 15),
                "recommendation": "⚠️ พบความผิดปกติร้ายแรง - กรุณาพบแพทย์ทันที",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }
        elif has_ulcer or max_severity >= 3:
            return {
                "risk_level": "Medium",
                "risk_score": 50 + min(len(detections) * 5, 30),
                "recommendation": "พบความผิดปกติปานกลาง - แนะนำให้พบแพทย์",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }
        else:
            return {
                "risk_level": "Low",
                "risk_score": 10 + min(len(detections) * 5, 20),
                "recommendation": "พบความผิดปกติเล็กน้อย - สังเกตอาการต่อไป",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }


class UltralyticsDetector:
    """Ultralytics YOLO .pt model detector for local inference"""

    CLASS_NAMES = TFLiteDetector.CLASS_NAMES
    SEVERITY_LEVELS = TFLiteDetector.SEVERITY_LEVELS
    CLASS_DESCRIPTIONS = TFLiteDetector.CLASS_DESCRIPTIONS
    COLORS = TFLiteDetector.COLORS

    def __init__(
        self,
        model_path: str = "models/best.pt",
        conf_threshold: float = 0.25,
        iou_threshold: float = 0.45,
        input_size: int = 640,
        device: str = "auto",
        **kwargs
    ):
        """
        Initialize Ultralytics YOLO detector

        Args:
            model_path: Path to .pt model file
            conf_threshold: Confidence threshold for detections
            iou_threshold: IoU threshold for NMS
            input_size: Input image size (default 640x640)
            device: Device to run on ('auto', 'cpu', 'mps', 'cuda', '0', etc.)
        """
        if not HAS_ULTRALYTICS:
            raise ImportError(
                "ultralytics not installed. Install with: pip install ultralytics"
            )

        self.model_path = Path(model_path)
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.input_size = input_size

        logger.info("=" * 60)
        logger.info("🚀 Initializing Ultralytics YOLO Detector (.pt)")
        logger.info("=" * 60)
        logger.info(f"📁 Model path: {self.model_path}")

        if not self.model_path.exists():
            raise FileNotFoundError(f"Model file not found: {self.model_path}")

        model_size_mb = self.model_path.stat().st_size / 1024 / 1024
        logger.info(f"✅ Model file found ({model_size_mb:.1f} MB)")

        # Load model
        self.model = YOLO(str(self.model_path))

        # Determine device
        if device == "auto":
            import torch
            if torch.cuda.is_available():
                self.device = "cuda"
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                self.device = "mps"  # Apple Silicon GPU
            else:
                self.device = "cpu"
        else:
            self.device = device

        logger.info(f"🖥️  Device: {self.device}")
        logger.info(f"📊 Confidence threshold: {self.conf_threshold}")
        logger.info(f"🎯 IoU threshold: {self.iou_threshold}")
        logger.info(f"📐 Input size: {self.input_size}")

        # Always use model's own class names (the .pt model knows its correct class order)
        model_names = self.model.names  # dict {0: 'class0', 1: 'class1', ...}
        self._class_names = [model_names[i] for i in sorted(model_names.keys())]
        logger.info(f"📋 Model classes ({len(self._class_names)}): {self._class_names}")

        if self._class_names != self.CLASS_NAMES:
            logger.warning(
                f"⚠️ Model class order differs from hardcoded CLASS_NAMES!"
            )
            logger.warning(f"   Model:    {self._class_names}")
            logger.warning(f"   Hardcoded: {self.CLASS_NAMES}")
            logger.info(f"   ✅ Using model's own class names (authoritative)")

        logger.info("=" * 60)
        logger.info("🎉 Ultralytics YOLO Detector initialized!")
        logger.info("=" * 60)

    def detect(self, image: np.ndarray) -> List[Dict]:
        """
        Detect objects in image using Ultralytics YOLO

        Args:
            image: Input image (BGR format, as from OpenCV)

        Returns:
            List of detections with boxes, scores, and class names
        """
        start_time = time.time()
        orig_height, orig_width = image.shape[:2]

        # Run inference
        results = self.model.predict(
            source=image,
            conf=self.conf_threshold,
            iou=self.iou_threshold,
            imgsz=self.input_size,
            device=self.device,
            verbose=False
        )

        # Parse results
        detections = []
        if results and len(results) > 0:
            result = results[0]
            if result.boxes is not None and len(result.boxes) > 0:
                boxes = result.boxes
                for i in range(len(boxes)):
                    # Get bounding box in xyxy format
                    x1, y1, x2, y2 = boxes.xyxy[i].cpu().numpy().astype(int)

                    # Clip to image boundaries
                    x1 = max(0, min(int(x1), orig_width))
                    y1 = max(0, min(int(y1), orig_height))
                    x2 = max(0, min(int(x2), orig_width))
                    y2 = max(0, min(int(y2), orig_height))

                    if x2 <= x1 or y2 <= y1:
                        continue

                    confidence = float(boxes.conf[i].cpu().numpy())
                    class_id = int(boxes.cls[i].cpu().numpy())

                    # Get class name
                    if class_id < len(self._class_names):
                        class_name = self._class_names[class_id]
                    else:
                        class_name = f"class_{class_id}"

                    severity_info = self.SEVERITY_LEVELS.get(class_name, {
                        "level": 0, "color": (128, 128, 128), "priority": "NORMAL"
                    })

                    detections.append({
                        'bbox': [x1, y1, x2, y2],
                        'score': confidence,
                        'class_id': class_id,
                        'class_name': class_name,
                        'class': class_name,
                        'severity': severity_info['level'],
                        'priority': severity_info['priority'],
                        'color': severity_info['color'],
                        'description': self.CLASS_DESCRIPTIONS.get(class_name, class_name)
                    })

        inference_time = (time.time() - start_time) * 1000
        logger.info(f"🔍 Ultralytics detected {len(detections)} objects in {inference_time:.1f}ms")
        for det in detections:
            logger.info(f"   {det['class_name']}: {det['score']:.2%} at {det['bbox']}")

        return detections

    def detect_multi_angle(self, images: List[np.ndarray]) -> Dict:
        """
        Detect lesions in multiple images (4 angles)

        Args:
            images: List of BGR images (front, left, right, palate)

        Returns:
            Combined detection results with statistics
        """
        angle_names = ["Front", "Left Cheek", "Right Cheek", "Palate/Tongue"]
        all_detections = []
        angle_results = []

        logger.info(f"🔍 Analyzing {len(images)} images with Ultralytics YOLO...")

        for idx, image in enumerate(images):
            angle_name = angle_names[idx] if idx < len(angle_names) else f"Angle {idx+1}"
            logger.info(f"   Analyzing {angle_name}...")

            detections = self.detect(image)

            angle_result = {
                "angle": angle_name,
                "angle_index": idx,
                "detections": detections,
                "detection_count": len(detections)
            }

            angle_results.append(angle_result)
            all_detections.extend(detections)

        # Calculate statistics
        severity_stats = self._calculate_severity_stats(all_detections)
        risk_assessment = self._assess_risk(all_detections)

        result = {
            "detected": len(all_detections) > 0,
            "total_detections": len(all_detections),
            "angle_results": angle_results,
            "severity_stats": severity_stats,
            "risk_assessment": risk_assessment,
            "model_version": f"Ultralytics YOLO ({self.model_path.name})",
            "confidence_threshold": self.conf_threshold
        }

        logger.info(f"✅ Detection complete: {len(all_detections)} total findings")
        return result

    def draw_detections(
        self,
        image: np.ndarray,
        detections: List[Dict],
        show_labels: bool = True,
        show_confidence: bool = True
    ) -> np.ndarray:
        """Draw detection boxes on image"""
        if not HAS_OPENCV:
            return image

        result_image = image.copy()

        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            color = det.get('color', (0, 255, 0))
            class_name = det.get('class_name', 'Unknown')
            score = det.get('score', 0)

            # Draw box
            cv2.rectangle(result_image, (x1, y1), (x2, y2), color, 2)

            if show_labels:
                label = class_name
                if show_confidence:
                    label = f"{class_name} {score:.1%}"

                # Background for label
                (label_w, label_h), baseline = cv2.getTextSize(
                    label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
                )
                cv2.rectangle(
                    result_image,
                    (x1, y1 - label_h - baseline - 4),
                    (x1 + label_w, y1),
                    color, -1
                )
                cv2.putText(
                    result_image, label,
                    (x1, y1 - baseline - 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    (255, 255, 255), 1
                )

        return result_image

    def _calculate_severity_stats(self, detections: List[Dict]) -> Dict:
        """Calculate severity statistics"""
        if not detections:
            return {
                "critical_count": 0, "high_count": 0, "moderate_count": 0,
                "low_count": 0, "normal_count": 0, "class_distribution": {}
            }

        stats = {
            "critical_count": sum(1 for d in detections if d.get("priority") == "CRITICAL"),
            "high_count": sum(1 for d in detections if d.get("priority") == "HIGH"),
            "moderate_count": sum(1 for d in detections if d.get("priority") == "MODERATE"),
            "low_count": sum(1 for d in detections if d.get("priority") == "LOW"),
            "normal_count": sum(1 for d in detections if d.get("priority") == "NORMAL"),
            "class_distribution": {}
        }

        for det in detections:
            class_name = det.get("class", "Unknown")
            stats["class_distribution"][class_name] = stats["class_distribution"].get(class_name, 0) + 1

        return stats

    def _assess_risk(self, detections: List[Dict]) -> Dict:
        """Assess overall risk"""
        if not detections:
            return {
                "risk_level": "Low",
                "risk_score": 0,
                "recommendation": "ไม่พบความผิดปกติ - สุขภาพช่องปากดีมาก"
            }

        max_severity = max((d.get("severity", 0) for d in detections), default=0)
        avg_severity = sum(d.get("severity", 0) for d in detections) / len(detections)

        has_cancer = any("cancer" in d.get("class", "").lower() for d in detections)
        has_ulcer = any("ulcer" in d.get("class", "").lower() for d in detections)

        if has_cancer or max_severity >= 5:
            return {
                "risk_level": "High",
                "risk_score": 85 + min(len(detections) * 3, 15),
                "recommendation": "⚠️ พบความผิดปกติร้ายแรง - กรุณาพบแพทย์ทันที",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }
        elif has_ulcer or max_severity >= 3:
            return {
                "risk_level": "Medium",
                "risk_score": 50 + min(len(detections) * 5, 30),
                "recommendation": "พบความผิดปกติปานกลาง - แนะนำให้พบแพทย์",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }
        else:
            return {
                "risk_level": "Low",
                "risk_score": 10 + min(len(detections) * 5, 20),
                "recommendation": "พบความผิดปกติเล็กน้อย - สังเกตอาการต่อไป",
                "max_severity": max_severity,
                "avg_severity": round(avg_severity, 2)
            }


def get_detector(
    model_path: str = "models/best.pt",
    conf_threshold: float = 0.25,
    use_cloud_api: bool = False,
    **kwargs
):
    """
    Factory function to create detector

    Priority:
    1. Ultralytics YOLO .pt (local inference - recommended)
    2. Cloud API (deployed model)
    3. TFLite (if tflite-runtime installed)
    4. OpenCV DNN with ONNX (if ONNX model exists)
    5. Mock detector (fallback for testing)

    Args:
        model_path: Path to model (.pt, .tflite, or .onnx)
        conf_threshold: Confidence threshold
        use_cloud_api: Whether to use Cloud API (default False)
        **kwargs: Additional arguments

    Returns:
        Detector instance
    """
    # Try Cloud API first (when explicitly requested)
    if use_cloud_api:
        try:
            logger.info("☁️ Attempting to use Cloud API detector...")
            return CloudAPIDetector(
                conf_threshold=conf_threshold,
                **kwargs
            )
        except Exception as e:
            logger.warning(f"⚠️ Cloud API detector failed: {e}")

    # Try Ultralytics YOLO .pt (local inference)
    pt_path = model_path.replace('.tflite', '.pt').replace('.onnx', '.pt')
    if HAS_ULTRALYTICS and Path(pt_path).exists():
        try:
            logger.info("🚀 Attempting to use Ultralytics YOLO detector (.pt)...")
            return UltralyticsDetector(
                model_path=pt_path,
                conf_threshold=conf_threshold,
                **kwargs
            )
        except Exception as e:
            logger.warning(f"⚠️ Ultralytics detector failed: {e}")

    # Try TFLite
    tflite_path = model_path.replace('.pt', '.tflite').replace('.onnx', '.tflite')
    if HAS_TFLITE:
        try:
            logger.info("🔄 Attempting to load TFLite model...")
            return TFLiteDetector(
                model_path=tflite_path,
                conf_threshold=conf_threshold,
                **kwargs
            )
        except Exception as e:
            logger.warning(f"⚠️ TFLite detector failed: {e}")

    # Try OpenCV DNN with ONNX
    onnx_path = model_path.replace('.tflite', '.onnx').replace('.pt', '.onnx')
    if Path(onnx_path).exists():
        logger.info("🔄 Attempting to load ONNX model with OpenCV DNN...")
        try:
            return OpenCVDNNDetector(
                model_path=onnx_path,
                conf_threshold=conf_threshold,
                **kwargs
            )
        except Exception as e:
            logger.warning(f"⚠️ OpenCV DNN detector failed: {e}")

    # Fallback to Mock detector
    logger.warning("⚠️ No real model available, using MOCK detector")
    return MockDetector(conf_threshold=conf_threshold, **kwargs)


if __name__ == "__main__":
    # Test the detector
    detector = get_detector()

    # Create a test image
    test_image = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.putText(
        test_image,
        "TFLite Detector Test",
        (100, 240),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (255, 255, 255),
        2
    )

    # Run detection
    detections = detector.detect(test_image)
    result_image = detector.draw_detections(test_image, detections)

    print(f"✅ Detector test completed - found {len(detections)} detections")
