"""
Smart Oral Station - ONNX AI Detector
Real-time oral lesion detection using ONNX Runtime
Detects 7 classes: cancer_inner, cancer_outer, ulcer, herpes_inner, herpes_outer, injury, Normal
"""

import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from pathlib import Path
import logging
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

# Optional imports
try:
    import cv2
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False
    logger.warning("OpenCV not available, using Pillow for image processing")

try:
    import onnxruntime as ort
    HAS_ONNX = True
    USE_OPENCV_DNN = False
except ImportError:
    HAS_ONNX = False
    USE_OPENCV_DNN = True  # Fall back to OpenCV DNN
    logger.warning("ONNX Runtime not available, using OpenCV DNN instead")

logger = logging.getLogger(__name__)


class OralLesionDetector:
    """ONNX-based oral lesion detector"""
    
    # Class definitions with severity levels (index must match Roboflow training order)
    CLASS_NAMES = {
        0: "Normal",
        1: "cancer_inner",
        2: "cancer_outer",
        3: "herpes_inner",
        4: "herpes_outer",
        5: "injury",
        6: "ulcer"
    }
    
    SEVERITY_LEVELS = {
        "cancer_inner": {"level": 5, "color": (0, 0, 255), "priority": "CRITICAL"},      # Red
        "cancer_outer": {"level": 5, "color": (0, 0, 200), "priority": "CRITICAL"},      # Dark Red
        "ulcer": {"level": 3, "color": (0, 165, 255), "priority": "HIGH"},               # Orange
        "herpes_inner": {"level": 2, "color": (0, 255, 255), "priority": "MODERATE"},    # Yellow
        "herpes_outer": {"level": 2, "color": (0, 200, 200), "priority": "MODERATE"},    # Yellow-Green
        "injury": {"level": 1, "color": (255, 150, 0), "priority": "LOW"},               # Blue
        "Normal": {"level": 0, "color": (0, 255, 0), "priority": "NORMAL"}               # Green
    }
    
    CLASS_DESCRIPTIONS = {
        "cancer_inner": "มะเร็งช่องปากด้านใน - ต้องรีบปรึกษาแพทย์ทันที",
        "cancer_outer": "มะเร็งช่องปากด้านนอก - ต้องรีบปรึกษาแพทย์ทันที",
        "ulcer": "แผลในปาก - ควรติดตามอาการ ถ้าไม่หายใน 2 สัปดาห์ให้พบแพทย์",
        "herpes_inner": "เริมในช่องปาก - โรคติดเชื้อไวรัส ควรพบแพทย์เพื่อรับยา",
        "herpes_outer": "เริมริมฝีปาก - โรคติดเชื้อไวรัส ควรพบแพทย์เพื่อรับยา",
        "injury": "บาดแผล/การบาดเจ็บ - สังเกตอาการ ควรหายใน 1-2 สัปดาห์",
        "Normal": "ไม่พบความผิดปกติ"
    }
    
    def __init__(self, model_path: str = "models/best.onnx", 
                 conf_threshold: float = 0.5,
                 iou_threshold: float = 0.45,
                 input_size: int = 640):
        """
        Initialize ONNX detector
        
        Args:
            model_path: Path to ONNX model file
            conf_threshold: Confidence threshold (0-1)
            iou_threshold: IoU threshold for NMS
            input_size: Model input size (typically 640)
        """
        self.model_path = Path(model_path)
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.input_size = input_size
        
        # Check if model exists
        if not self.model_path.exists():
            raise FileNotFoundError(f"❌ ONNX model not found at {self.model_path}")
        
        # Initialize ONNX Runtime session or OpenCV DNN
        try:
            logger.info(f"🚀 Loading ONNX model from {self.model_path}")

            if HAS_ONNX and not USE_OPENCV_DNN:
                # Use ONNX Runtime (x86/x64)
                logger.info("   Using ONNX Runtime backend")
                providers = ['CPUExecutionProvider']

                self.session = ort.InferenceSession(
                    str(self.model_path),
                    providers=providers
                )

                # Get model input/output details
                self.input_name = self.session.get_inputs()[0].name
                self.output_names = [output.name for output in self.session.get_outputs()]

                # Get input shape
                input_shape = self.session.get_inputs()[0].shape
                logger.info(f"✅ Model loaded successfully (ONNX Runtime)")
                logger.info(f"   Input: {self.input_name} - Shape: {input_shape}")
                logger.info(f"   Outputs: {self.output_names}")
                logger.info(f"   Providers: {self.session.get_providers()}")

                self.use_opencv_dnn = False

            else:
                # Use OpenCV DNN (ARM/Raspberry Pi)
                logger.info("   Using OpenCV DNN backend")

                if not HAS_OPENCV:
                    raise RuntimeError("OpenCV not available, cannot load model")

                self.net = cv2.dnn.readNetFromONNX(str(self.model_path))
                self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_DEFAULT)
                self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)

                logger.info(f"✅ Model loaded successfully (OpenCV DNN)")
                logger.info(f"   Backend: OpenCV DNN")
                logger.info(f"   Target: CPU")

                self.use_opencv_dnn = True
                self.session = None

        except Exception as e:
            logger.error(f"❌ Failed to load ONNX model: {e}")
            raise
    
    def preprocess(self, image: np.ndarray) -> Tuple[np.ndarray, Tuple[int, int], Tuple[float, float]]:
        """
        Preprocess image for ONNX model
        
        Args:
            image: Input BGR image
            
        Returns:
            Tuple of (preprocessed_image, original_shape, scale_factors)
        """
        original_shape = image.shape[:2]  # (height, width)
        
        # Resize with letterbox (maintain aspect ratio)
        image_resized = self.letterbox(image, new_shape=self.input_size)
        
        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(image_resized, cv2.COLOR_BGR2RGB)
        
        # Normalize to [0, 1]
        image_normalized = image_rgb.astype(np.float32) / 255.0
        
        # Transpose to (batch, channels, height, width)
        image_transposed = np.transpose(image_normalized, (2, 0, 1))
        
        # Add batch dimension
        image_batch = np.expand_dims(image_transposed, axis=0)
        
        # Calculate scale factors for post-processing
        scale_h = original_shape[0] / self.input_size
        scale_w = original_shape[1] / self.input_size
        
        return image_batch, original_shape, (scale_h, scale_w)
    
    def letterbox(self, image: np.ndarray, new_shape: int = 640, 
                  color: Tuple[int, int, int] = (114, 114, 114)) -> np.ndarray:
        """
        Resize image with letterbox (keep aspect ratio, pad with gray)
        
        Args:
            image: Input image
            new_shape: Target size
            color: Padding color
            
        Returns:
            Resized and padded image
        """
        shape = image.shape[:2]  # current shape [height, width]
        
        # Scale ratio (new / old)
        r = min(new_shape / shape[0], new_shape / shape[1])
        
        # Compute padding
        new_unpad = (int(round(shape[1] * r)), int(round(shape[0] * r)))
        dw = new_shape - new_unpad[0]  # width padding
        dh = new_shape - new_unpad[1]  # height padding
        
        dw /= 2  # divide padding into 2 sides
        dh /= 2
        
        # Resize
        if shape[::-1] != new_unpad:
            image = cv2.resize(image, new_unpad, interpolation=cv2.INTER_LINEAR)
        
        # Add border
        top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
        left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
        image = cv2.copyMakeBorder(image, top, bottom, left, right, 
                                   cv2.BORDER_CONSTANT, value=color)
        
        return image
    
    def postprocess(self, outputs: np.ndarray, original_shape: Tuple[int, int], 
                   scale_factors: Tuple[float, float]) -> List[Dict[str, Any]]:
        """
        Post-process ONNX model outputs
        
        Args:
            outputs: Raw model outputs
            original_shape: Original image shape (height, width)
            scale_factors: Scale factors for bbox conversion
            
        Returns:
            List of detections with bboxes, scores, and class names
        """
        detections = []
        
        # YOLOv5/v8 output format: [batch, num_detections, 85]
        # 85 = [x, y, w, h, confidence, class1_prob, class2_prob, ...]
        predictions = outputs[0]  # Remove batch dimension
        
        # Filter by confidence
        mask = predictions[:, 4] >= self.conf_threshold
        predictions = predictions[mask]
        
        if len(predictions) == 0:
            return detections
        
        # Extract boxes, scores, and class IDs
        boxes = predictions[:, :4]
        scores = predictions[:, 4]
        class_scores = predictions[:, 5:]
        class_ids = np.argmax(class_scores, axis=1)
        
        # Convert boxes from center format to corner format
        boxes = self.xywh2xyxy(boxes)
        
        # Scale boxes back to original image size
        scale_h, scale_w = scale_factors
        boxes[:, [0, 2]] *= scale_w
        boxes[:, [1, 3]] *= scale_h
        
        # Apply NMS (Non-Maximum Suppression)
        indices = self.nms(boxes, scores, self.iou_threshold)
        
        # Build detections list
        for idx in indices:
            box = boxes[idx]
            score = float(scores[idx])
            class_id = int(class_ids[idx])
            class_name = self.CLASS_NAMES.get(class_id, f"Unknown_{class_id}")
            
            # Get severity info
            severity_info = self.SEVERITY_LEVELS.get(class_name, {"level": 0, "color": (128, 128, 128), "priority": "UNKNOWN"})
            
            detection = {
                "bbox": [int(box[0]), int(box[1]), int(box[2] - box[0]), int(box[3] - box[1])],  # [x, y, w, h]
                "score": score,
                "class": class_name,
                "class_id": class_id,
                "description": self.CLASS_DESCRIPTIONS.get(class_name, "Unknown condition"),
                "severity": severity_info["level"],
                "priority": severity_info["priority"],
                "color": severity_info["color"]
            }
            
            detections.append(detection)
            logger.info(f"   ✓ Detected: {class_name} ({score:.2%}) - {severity_info['priority']}")
        
        return detections
    
    def xywh2xyxy(self, boxes: np.ndarray) -> np.ndarray:
        """Convert boxes from [x_center, y_center, width, height] to [x1, y1, x2, y2]"""
        boxes_xyxy = np.copy(boxes)
        boxes_xyxy[:, 0] = boxes[:, 0] - boxes[:, 2] / 2  # x1
        boxes_xyxy[:, 1] = boxes[:, 1] - boxes[:, 3] / 2  # y1
        boxes_xyxy[:, 2] = boxes[:, 0] + boxes[:, 2] / 2  # x2
        boxes_xyxy[:, 3] = boxes[:, 1] + boxes[:, 3] / 2  # y2
        return boxes_xyxy
    
    def nms(self, boxes: np.ndarray, scores: np.ndarray, iou_threshold: float) -> List[int]:
        """
        Non-Maximum Suppression
        
        Args:
            boxes: Bounding boxes [N, 4] in xyxy format
            scores: Confidence scores [N]
            iou_threshold: IoU threshold
            
        Returns:
            List of indices to keep
        """
        # Sort by score
        sorted_indices = np.argsort(scores)[::-1]
        
        keep = []
        while len(sorted_indices) > 0:
            # Pick the box with highest score
            idx = sorted_indices[0]
            keep.append(idx)
            
            if len(sorted_indices) == 1:
                break
            
            # Calculate IoU with remaining boxes
            ious = self.calculate_iou(boxes[idx], boxes[sorted_indices[1:]])
            
            # Remove boxes with IoU > threshold
            sorted_indices = sorted_indices[1:][ious <= iou_threshold]
        
        return keep
    
    def calculate_iou(self, box: np.ndarray, boxes: np.ndarray) -> np.ndarray:
        """Calculate IoU between one box and multiple boxes"""
        # Calculate intersection area
        x1 = np.maximum(box[0], boxes[:, 0])
        y1 = np.maximum(box[1], boxes[:, 1])
        x2 = np.minimum(box[2], boxes[:, 2])
        y2 = np.minimum(box[3], boxes[:, 3])
        
        intersection = np.maximum(0, x2 - x1) * np.maximum(0, y2 - y1)
        
        # Calculate union area
        box_area = (box[2] - box[0]) * (box[3] - box[1])
        boxes_area = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
        union = box_area + boxes_area - intersection
        
        # Calculate IoU
        iou = intersection / (union + 1e-6)
        return iou
    
    def detect(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Run detection on image

        Args:
            image: Input BGR image (from OpenCV)

        Returns:
            List of detections
        """
        # Preprocess
        input_tensor, original_shape, scale_factors = self.preprocess(image)

        # Run inference
        if self.use_opencv_dnn:
            # OpenCV DNN inference
            self.net.setInput(input_tensor)
            outputs = self.net.forward()
            # Reshape to match ONNX Runtime format [1, num_detections, 85]
            outputs = outputs.reshape(1, outputs.shape[1], outputs.shape[2])
        else:
            # ONNX Runtime inference
            outputs = self.session.run(self.output_names, {self.input_name: input_tensor})

        # Postprocess
        detections = self.postprocess(outputs[0], original_shape, scale_factors)

        return detections
    
    def detect_multi_angle(self, images: List[np.ndarray]) -> Dict[str, Any]:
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
            "model_version": "ONNX YOLOv5/v8",
            "confidence_threshold": self.conf_threshold
        }
        
        logger.info(f"✅ Detection complete: {len(all_detections)} total findings")
        logger.info(f"   Risk Level: {risk_assessment['risk_level']}")
        
        return result
    
    def _calculate_severity_stats(self, detections: List[Dict[str, Any]]) -> Dict[str, Any]:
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
    
    def _assess_risk(self, detections: List[Dict[str, Any]]) -> Dict[str, Any]:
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
    
    def draw_detections(self, image: np.ndarray, detections: List[Dict[str, Any]]) -> np.ndarray:
        """
        Draw bounding boxes and labels on image
        
        Args:
            image: Input BGR image
            detections: List of detections
            
        Returns:
            Image with drawn detections
        """
        result_image = image.copy()
        
        for detection in detections:
            bbox = detection["bbox"]  # [x, y, w, h]
            x, y, w, h = bbox
            score = detection["score"]
            class_name = detection["class"]
            color = detection.get("color", (0, 255, 0))
            priority = detection.get("priority", "")
            
            # Draw rectangle
            cv2.rectangle(result_image, (x, y), (x + w, y + h), color, 3)
            
            # Draw label background
            label = f"{class_name}: {score:.2%}"
            label_size, baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            y_label = max(y, label_size[1] + 10)
            
            cv2.rectangle(result_image, 
                         (x, y_label - label_size[1] - 10),
                         (x + label_size[0], y_label + baseline - 10),
                         color, -1)
            
            # Draw label text
            cv2.putText(result_image, label, (x, y_label - 7),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Draw priority badge
            if priority in ["CRITICAL", "HIGH"]:
                cv2.putText(result_image, priority, (x, y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        return result_image


# Singleton instance
_detector_instance: Optional[OralLesionDetector] = None


def get_detector(model_path: str = "models/best.onnx", 
                conf_threshold: float = 0.5) -> OralLesionDetector:
    """Get or create detector instance"""
    global _detector_instance
    
    if _detector_instance is None:
        _detector_instance = OralLesionDetector(
            model_path=model_path,
            conf_threshold=conf_threshold
        )
    
    return _detector_instance
