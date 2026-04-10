"""
Image Quality Bridge — Domain Gap Solver
แก้ปัญหาภาพจากกล้อง USB คุณภาพต่ำ ไม่ตรงกับ Training Dataset ที่ชัดมาก

ปัญหา:
  - Training data = ภาพถ่ายทางการแพทย์คุณภาพสูง (ชัด, แสงดี, สีถูกต้อง)
  - กล้อง USB จริง = เบลอ, มืด, สีเพี้ยน, noise สูง

วิธีแก้:
  1. ประเมินคุณภาพภาพ (blur, brightness, contrast, color)
  2. เลือก enhancement pipeline ที่เหมาะสมกับสภาพภาพ
  3. สร้างหลาย variant ของภาพ (TTA - Test Time Augmentation)
  4. รัน detection บนทุก variant แล้วรวมผลลัพธ์ (ensemble)
"""

import numpy as np
import logging
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass

try:
    import cv2
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False

logger = logging.getLogger(__name__)


# ============================================================================
# Image Quality Assessment
# ============================================================================
@dataclass
class ImageQualityReport:
    """ผลการประเมินคุณภาพภาพ"""
    blur_score: float        # 0=เบลอมาก, 100=คมชัดมาก (Laplacian variance)
    brightness: float        # 0=มืดมาก, 255=สว่างมาก
    contrast: float          # ค่า std ของ luminance
    saturation: float        # ความอิ่มตัวของสี
    is_blurry: bool          # เบลอเกินไปหรือไม่
    is_dark: bool            # มืดเกินไปหรือไม่
    is_overexposed: bool     # สว่างเกินไปหรือไม่
    is_low_contrast: bool    # contrast ต่ำเกินไปหรือไม่
    overall_quality: str     # "good", "moderate", "poor"
    quality_score: float     # 0-100 คะแนนรวม
    recommended_strategy: str  # "minimal", "moderate", "aggressive", "extreme"


def assess_image_quality(image: np.ndarray) -> ImageQualityReport:
    """
    ประเมินคุณภาพภาพอย่างละเอียด เพื่อเลือก enhancement strategy ที่เหมาะสม
    
    Args:
        image: BGR image จาก OpenCV
        
    Returns:
        ImageQualityReport
    """
    if not HAS_OPENCV:
        return ImageQualityReport(
            blur_score=50, brightness=128, contrast=50, saturation=50,
            is_blurry=False, is_dark=False, is_overexposed=False,
            is_low_contrast=False, overall_quality="moderate",
            quality_score=50, recommended_strategy="moderate"
        )
    
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # 1. Blur Detection (Laplacian Variance)
    # ค่ายิ่งสูง = ภาพยิ่งคมชัด (ทั่วไป: <50=เบลอมาก, 50-200=ปานกลาง, >200=ชัด)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    blur_score = min(laplacian_var, 500)  # cap ที่ 500
    
    # 2. Brightness (Mean of grayscale)
    brightness = float(np.mean(gray))
    
    # 3. Contrast (Std deviation of luminance)
    contrast = float(np.std(gray))
    
    # 4. Saturation (Mean saturation in HSV)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    saturation = float(np.mean(hsv[:, :, 1]))
    
    # 5. ตัดสินคุณภาพแต่ละมิติ
    is_blurry = laplacian_var < 100          # threshold สำหรับภาพในปาก
    is_dark = brightness < 80
    is_overexposed = brightness > 200
    is_low_contrast = contrast < 35
    
    # 6. คำนวณคะแนนรวม (0-100)
    score = 0
    
    # Blur score (0-40 points)
    if laplacian_var >= 200:
        score += 40
    elif laplacian_var >= 100:
        score += 25
    elif laplacian_var >= 50:
        score += 15
    else:
        score += max(0, laplacian_var / 5)
    
    # Brightness score (0-20 points) - best around 100-170
    if 80 <= brightness <= 200:
        score += 20
    elif 50 <= brightness <= 230:
        score += 10
    else:
        score += 5
    
    # Contrast score (0-20 points)
    if contrast >= 50:
        score += 20
    elif contrast >= 35:
        score += 12
    else:
        score += max(0, contrast / 3)
    
    # Saturation score (0-20 points)
    if 40 <= saturation <= 160:
        score += 20
    elif 20 <= saturation <= 200:
        score += 12
    else:
        score += 5
    
    quality_score = min(100, score)
    
    # 7. ตัดสินคุณภาพรวมและเลือก strategy
    if quality_score >= 70:
        overall_quality = "good"
        recommended_strategy = "minimal"
    elif quality_score >= 45:
        overall_quality = "moderate"
        recommended_strategy = "moderate"
    elif quality_score >= 25:
        overall_quality = "poor"
        recommended_strategy = "aggressive"
    else:
        overall_quality = "very_poor"
        recommended_strategy = "extreme"
    
    report = ImageQualityReport(
        blur_score=round(laplacian_var, 1),
        brightness=round(brightness, 1),
        contrast=round(contrast, 1),
        saturation=round(saturation, 1),
        is_blurry=is_blurry,
        is_dark=is_dark,
        is_overexposed=is_overexposed,
        is_low_contrast=is_low_contrast,
        overall_quality=overall_quality,
        quality_score=round(quality_score, 1),
        recommended_strategy=recommended_strategy
    )
    
    logger.info(f"📊 Image Quality: {overall_quality} (score={quality_score:.0f}/100)")
    logger.info(f"   Blur={laplacian_var:.0f} {'⚠️BLURRY' if is_blurry else '✓'} | "
                f"Bright={brightness:.0f} {'⚠️DARK' if is_dark else '⚠️BRIGHT' if is_overexposed else '✓'} | "
                f"Contrast={contrast:.0f} {'⚠️LOW' if is_low_contrast else '✓'} | "
                f"Sat={saturation:.0f}")
    logger.info(f"   → Strategy: {recommended_strategy}")
    
    return report


# ============================================================================
# Domain-Adaptive Enhancement Strategies
# ============================================================================
def enhance_for_detection(image: np.ndarray, strategy: str = "auto",
                          quality_report: Optional[ImageQualityReport] = None) -> np.ndarray:
    """
    ปรับปรุงภาพให้ใกล้เคียง training data มากที่สุด
    
    Args:
        image: BGR image
        strategy: "minimal", "moderate", "aggressive", "extreme", หรือ "auto"
        quality_report: ผลประเมินคุณภาพ (ถ้าไม่ส่งมาจะประเมินเอง)
    
    Returns:
        Enhanced BGR image
    """
    if not HAS_OPENCV:
        return image
    
    if strategy == "auto":
        if quality_report is None:
            quality_report = assess_image_quality(image)
        strategy = quality_report.recommended_strategy
    
    if strategy == "minimal":
        return _enhance_minimal(image, quality_report)
    elif strategy == "moderate":
        return _enhance_moderate(image, quality_report)
    elif strategy == "aggressive":
        return _enhance_aggressive(image, quality_report)
    elif strategy == "extreme":
        return _enhance_extreme(image, quality_report)
    else:
        return _enhance_moderate(image, quality_report)


def _enhance_minimal(image: np.ndarray, qr: Optional[ImageQualityReport] = None) -> np.ndarray:
    """ปรับปรุงเล็กน้อย — สำหรับภาพคุณภาพดีอยู่แล้ว"""
    result = image.copy()
    
    # 1. Light CLAHE
    lab = cv2.cvtColor(result, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    result = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
    
    # 2. Gentle sharpen
    blurred = cv2.GaussianBlur(result, (0, 0), 2.0)
    result = cv2.addWeighted(result, 1.3, blurred, -0.3, 0)
    
    return result


def _enhance_moderate(image: np.ndarray, qr: Optional[ImageQualityReport] = None) -> np.ndarray:
    """ปรับปรุงปานกลาง — สำหรับภาพค่อนข้างมืด/เบลอเล็กน้อย"""
    result = image.copy()
    
    # 1. White balance correction (Gray World)
    result = _auto_white_balance(result)
    
    # 2. Brightness/Gamma correction ถ้ามืดเกินไป
    if qr and qr.is_dark:
        result = _gamma_correction(result, gamma=0.7)  # brighten
    elif qr and qr.is_overexposed:
        result = _gamma_correction(result, gamma=1.4)  # darken
    
    # 3. CLAHE (moderate)
    lab = cv2.cvtColor(result, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    result = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
    
    # 4. Bilateral filter (denoise but keep edges)
    result = cv2.bilateralFilter(result, d=5, sigmaColor=50, sigmaSpace=50)
    
    # 5. Unsharp mask
    blurred = cv2.GaussianBlur(result, (0, 0), 3.0)
    result = cv2.addWeighted(result, 1.5, blurred, -0.5, 0)
    
    # 6. Tissue color boost
    result = _boost_tissue_colors(result)
    
    return result


def _enhance_aggressive(image: np.ndarray, qr: Optional[ImageQualityReport] = None) -> np.ndarray:
    """ปรับปรุงอย่างแรง — สำหรับภาพเบลอ/มืดมาก"""
    result = image.copy()
    
    # 1. White balance
    result = _auto_white_balance(result)
    
    # 2. Aggressive gamma correction
    if qr and qr.is_dark:
        result = _gamma_correction(result, gamma=0.55)
    elif qr and qr.is_overexposed:
        result = _gamma_correction(result, gamma=1.5)
    else:
        result = _gamma_correction(result, gamma=0.8)
    
    # 3. Bilateral denoise (preserve edges)
    result = cv2.bilateralFilter(result, d=7, sigmaColor=60, sigmaSpace=60)
    
    # 4. Strong CLAHE
    lab = cv2.cvtColor(result, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    result = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
    
    # 5. Multi-scale sharpening (ดีกว่า single unsharp mask)
    result = _multi_scale_sharpen(result)
    
    # 6. Aggressive color boost for tissue
    result = _boost_tissue_colors(result, strength=1.4)
    
    # 7. Dehazing (ช่วยกับภาพมัว/ฝ้า)
    result = _simple_dehaze(result)
    
    return result


def _enhance_extreme(image: np.ndarray, qr: Optional[ImageQualityReport] = None) -> np.ndarray:
    """ปรับปรุงขั้นสุด — สำหรับภาพแย่มากจริงๆ"""
    result = image.copy()
    
    # 1. White balance
    result = _auto_white_balance(result)
    
    # 2. Heavy gamma
    if qr and qr.brightness < 60:
        result = _gamma_correction(result, gamma=0.4)
    elif qr and qr.is_dark:
        result = _gamma_correction(result, gamma=0.5)
    else:
        result = _gamma_correction(result, gamma=0.7)
    
    # 3. Strong bilateral denoise
    result = cv2.bilateralFilter(result, d=9, sigmaColor=75, sigmaSpace=75)
    
    # 4. Very strong CLAHE
    lab = cv2.cvtColor(result, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=5.0, tileGridSize=(4, 4))  # smaller tiles = more local
    l = clahe.apply(l)
    result = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
    
    # 5. Multi-scale sharpen (stronger)
    result = _multi_scale_sharpen(result, strength=2.0)
    
    # 6. Color correction: strong tissue boost
    result = _boost_tissue_colors(result, strength=1.6)
    
    # 7. Dehazing
    result = _simple_dehaze(result)
    
    # 8. Final contrast stretch
    result = _contrast_stretch(result)
    
    return result


# ============================================================================
# Enhancement Utility Functions
# ============================================================================
def _auto_white_balance(image: np.ndarray) -> np.ndarray:
    """Gray World Algorithm — ปรับสมดุลสีขาว"""
    result = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).astype(np.float32)
    avg_a = np.average(result[:, :, 1])
    avg_b = np.average(result[:, :, 2])
    result[:, :, 1] = result[:, :, 1] - ((avg_a - 128) * (result[:, :, 0] / 255.0) * 1.1)
    result[:, :, 2] = result[:, :, 2] - ((avg_b - 128) * (result[:, :, 0] / 255.0) * 1.1)
    result = np.clip(result, 0, 255).astype(np.uint8)
    return cv2.cvtColor(result, cv2.COLOR_LAB2BGR)


def _gamma_correction(image: np.ndarray, gamma: float = 1.0) -> np.ndarray:
    """Gamma correction — gamma<1=สว่างขึ้น, gamma>1=มืดลง"""
    inv_gamma = 1.0 / gamma
    table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in range(256)]).astype("uint8")
    return cv2.LUT(image, table)


def _multi_scale_sharpen(image: np.ndarray, strength: float = 1.5) -> np.ndarray:
    """Multi-scale sharpening — ดีกว่า single unsharp mask มาก"""
    # Fine detail (sigma=1)
    blur_fine = cv2.GaussianBlur(image, (0, 0), 1.0)
    detail_fine = cv2.subtract(image, blur_fine)
    
    # Medium detail (sigma=3)
    blur_med = cv2.GaussianBlur(image, (0, 0), 3.0)
    detail_med = cv2.subtract(image, blur_med)
    
    # Combine: original + weighted details
    result = image.astype(np.float32)
    result += detail_fine.astype(np.float32) * (strength * 0.7)
    result += detail_med.astype(np.float32) * (strength * 0.3)
    
    return np.clip(result, 0, 255).astype(np.uint8)


def _boost_tissue_colors(image: np.ndarray, strength: float = 1.2) -> np.ndarray:
    """
    เพิ่มความชัดเจนของสีเนื้อเยื่อในช่องปาก
    - เพิ่ม Red/Pink (เนื้อเยื่อปกติ, เลือดออก)
    - เพิ่ม Saturation เพื่อให้สีชัดเจนขึ้น
    - ลด Blue noise
    """
    # Boost saturation in HSV
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * strength, 0, 255)
    result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    
    # Boost red channel (oral tissues), reduce blue noise
    result_float = result.astype(np.float32)
    result_float[:, :, 2] = np.clip(result_float[:, :, 2] * min(strength, 1.15), 0, 255)  # Red
    result_float[:, :, 0] = np.clip(result_float[:, :, 0] * 0.93, 0, 255)  # Blue down
    
    return result_float.astype(np.uint8)


def _simple_dehaze(image: np.ndarray) -> np.ndarray:
    """
    Simple dehazing — ลดหมอก/ฝ้า ที่เกิดจากแสงสะท้อนในปาก
    ใช้ Dark Channel Prior แบบง่าย
    """
    # Calculate dark channel
    min_channel = np.min(image, axis=2)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
    dark_channel = cv2.erode(min_channel, kernel)
    
    # Estimate atmospheric light (top 0.1% brightest in dark channel)
    flat_dark = dark_channel.flatten()
    num_pixels = len(flat_dark)
    num_top = max(int(num_pixels * 0.001), 1)
    indices = np.argsort(flat_dark)[-num_top:]
    
    atmospheric_light = np.mean(image.reshape(-1, 3)[indices], axis=0)
    atmospheric_light = np.clip(atmospheric_light, 1, 255)
    
    # Estimate transmission
    normalized = image.astype(np.float32) / atmospheric_light
    min_normalized = np.min(normalized, axis=2)
    kernel_small = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
    transmission = 1.0 - 0.7 * cv2.erode(min_normalized, kernel_small)
    transmission = np.clip(transmission, 0.1, 1.0)
    
    # Recover scene
    result = np.zeros_like(image, dtype=np.float32)
    for c in range(3):
        result[:, :, c] = (image[:, :, c].astype(np.float32) - atmospheric_light[c]) / transmission + atmospheric_light[c]
    
    return np.clip(result, 0, 255).astype(np.uint8)


def _contrast_stretch(image: np.ndarray) -> np.ndarray:
    """Linear contrast stretching — ใช้ช่วง dynamic range ให้เต็ม"""
    result = image.copy()
    for c in range(3):
        channel = result[:, :, c]
        p2, p98 = np.percentile(channel, (2, 98))
        if p98 > p2:
            result[:, :, c] = np.clip(
                (channel.astype(np.float32) - p2) / (p98 - p2) * 255,
                0, 255
            ).astype(np.uint8)
    return result


# ============================================================================
# Test-Time Augmentation (TTA) — สร้างหลาย variant สำหรับ detection
# ============================================================================
def generate_detection_variants(image: np.ndarray, 
                                quality_report: Optional[ImageQualityReport] = None,
                                max_variants: int = 4) -> List[Tuple[str, np.ndarray]]:
    """
    สร้างหลาย variant ของภาพสำหรับรัน detection หลายรอบ
    แต่ละ variant ใช้ enhancement คนละแบบ เพื่อจับรอยโรคที่อาจพลาดไปจากวิธีใดวิธีหนึ่ง
    
    Args:
        image: Original BGR image
        quality_report: ผลประเมินคุณภาพ
        max_variants: จำนวน variant สูงสุด
        
    Returns:
        List of (variant_name, enhanced_image) tuples
    """
    if not HAS_OPENCV:
        return [("original", image)]
    
    if quality_report is None:
        quality_report = assess_image_quality(image)
    
    variants = []
    
    # Variant 1: ตามที่ quality assessment แนะนำ (always included)
    primary = enhance_for_detection(image, strategy=quality_report.recommended_strategy,
                                     quality_report=quality_report)
    variants.append(("primary_enhanced", primary))
    
    # ถ้าภาพคุณภาพดีอยู่แล้ว ไม่ต้องสร้าง variant เยอะ
    if quality_report.quality_score >= 70 and max_variants <= 2:
        return variants
    
    # Variant 2: Aggressive enhancement (จับรอยโรคสีอ่อน)
    if len(variants) < max_variants:
        aggressive = _enhance_aggressive(image, quality_report)
        variants.append(("aggressive_enhanced", aggressive))
    
    # Variant 3: Color-focused (เน้นสีเนื้อเยื่อ, เพิ่ม saturation สูงมาก)
    if len(variants) < max_variants:
        color_focused = _create_color_focused_variant(image, quality_report)
        variants.append(("color_focused", color_focused))
    
    # Variant 4: Contrast-focused (เน้น contrast สูงมากเพื่อจับขอบ)
    if len(variants) < max_variants:
        contrast_focused = _create_contrast_focused_variant(image)
        variants.append(("contrast_focused", contrast_focused))
    
    return variants


def _create_color_focused_variant(image: np.ndarray, 
                                   qr: Optional[ImageQualityReport] = None) -> np.ndarray:
    """Variant ที่เน้นสีเป็นหลัก — จับ red patches, white patches, ulcers"""
    result = image.copy()
    
    # 1. White balance
    result = _auto_white_balance(result)
    
    # 2. Gamma correction ถ้ามืด
    if qr and qr.is_dark:
        result = _gamma_correction(result, gamma=0.6)
    
    # 3. Strong saturation boost
    hsv = cv2.cvtColor(result, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.8, 0, 255)  # Very strong
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.1, 0, 255)  # Slight value boost
    result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    
    # 4. CLAHE 
    lab = cv2.cvtColor(result, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    result = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
    
    # 5. Strong red boost (cancer/ulcer เป็นสีแดง)
    result_float = result.astype(np.float32)
    result_float[:, :, 2] = np.clip(result_float[:, :, 2] * 1.2, 0, 255)  # Red up
    result_float[:, :, 0] = np.clip(result_float[:, :, 0] * 0.85, 0, 255)  # Blue down
    result = result_float.astype(np.uint8)
    
    return result


def _create_contrast_focused_variant(image: np.ndarray) -> np.ndarray:
    """Variant ที่เน้น contrast สูง — จับ edges/boundaries ของรอยโรค"""
    result = image.copy()
    
    # 1. Very strong CLAHE
    lab = cv2.cvtColor(result, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=6.0, tileGridSize=(4, 4))
    l = clahe.apply(l)
    result = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
    
    # 2. Strong unsharp mask
    blurred = cv2.GaussianBlur(result, (0, 0), 4.0)
    result = cv2.addWeighted(result, 2.0, blurred, -1.0, 0)
    
    # 3. Contrast stretch
    result = _contrast_stretch(result)
    
    return result


# ============================================================================
# Multi-Pass Detection Merger
# ============================================================================
def merge_detections(all_variant_detections: List[Tuple[str, List[Dict[str, Any]]]],
                     iou_threshold: float = 0.4,
                     min_votes: int = 1) -> List[Dict[str, Any]]:
    """
    รวมผลลัพธ์จากหลาย variant โดย:
    1. รวม detections ทั้งหมด
    2. จัดกลุ่ม detections ที่ overlap กัน (NMS)
    3. เพิ่ม confidence ถ้าหลาย variant เห็นตรงกัน
    4. กรอง detection ที่มี votes ไม่ถึง min_votes
    
    Args:
        all_variant_detections: List of (variant_name, detections_list)
        iou_threshold: IoU threshold สำหรับจับกลุ่ม
        min_votes: จำนวน variant ขั้นต่ำที่ต้องเห็นตรงกัน
        
    Returns:
        Merged detections list
    """
    if not all_variant_detections:
        return []
    
    # Flatten all detections with source variant info
    all_dets = []
    for variant_name, dets in all_variant_detections:
        for det in dets:
            det_copy = dict(det)
            det_copy["_source_variant"] = variant_name
            all_dets.append(det_copy)
    
    if not all_dets:
        return []
    
    logger.info(f"🔀 Merging {len(all_dets)} detections from {len(all_variant_detections)} variants...")
    
    # Group overlapping detections
    groups = _group_overlapping_detections(all_dets, iou_threshold)
    
    # Merge each group into a single detection
    merged = []
    for group in groups:
        if len(group) >= min_votes:
            merged_det = _merge_detection_group(group)
            merged.append(merged_det)
    
    logger.info(f"✅ Merged into {len(merged)} unique detections (from {len(all_dets)} raw)")
    
    return merged


def _group_overlapping_detections(detections: List[Dict], iou_threshold: float) -> List[List[Dict]]:
    """จัดกลุ่ม detections ที่ overlap กัน"""
    if not detections:
        return []
    
    # Sort by score descending
    sorted_dets = sorted(detections, key=lambda x: x.get("score", 0), reverse=True)
    
    used = set()
    groups = []
    
    for i, det in enumerate(sorted_dets):
        if i in used:
            continue
        
        group = [det]
        used.add(i)
        
        bbox_i = det.get("bbox", [0, 0, 0, 0])
        
        for j in range(i + 1, len(sorted_dets)):
            if j in used:
                continue
            
            bbox_j = sorted_dets[j].get("bbox", [0, 0, 0, 0])
            iou = _compute_iou(bbox_i, bbox_j)
            
            # Same class AND overlapping
            if iou >= iou_threshold and det.get("class") == sorted_dets[j].get("class"):
                group.append(sorted_dets[j])
                used.add(j)
        
        groups.append(group)
    
    return groups


def _merge_detection_group(group: List[Dict]) -> Dict:
    """รวม detections ในกลุ่มเดียวกันเป็น detection เดียว"""
    if len(group) == 1:
        result = dict(group[0])
        result["_votes"] = 1
        result.pop("_source_variant", None)
        return result
    
    # ใช้ bbox จาก detection ที่ confidence สูงสุด
    best = max(group, key=lambda x: x.get("score", 0))
    result = dict(best)
    
    # Boost confidence based on number of votes
    # ถ้าหลาย variant เห็นตรงกัน → มั่นใจมากขึ้น
    original_score = best.get("score", 0)
    vote_bonus = min(len(group) - 1, 3) * 0.05  # +5% per extra vote, max +15%
    boosted_score = min(original_score + vote_bonus, 0.99)
    
    result["score"] = round(boosted_score, 4)
    result["_votes"] = len(group)
    result["_sources"] = list(set(d.get("_source_variant", "?") for d in group))
    result.pop("_source_variant", None)
    
    logger.info(f"   ✓ {result.get('class', '?')}: {original_score:.2%} → {boosted_score:.2%} ({len(group)} votes)")
    
    return result


def _compute_iou(box1: list, box2: list) -> float:
    """คำนวณ IoU ระหว่าง 2 bounding boxes"""
    # boxes อาจเป็น [x, y, w, h] หรือ [x1, y1, x2, y2]
    # ตรวจสอบว่าเป็นแบบไหน (ถ้า w/h เป็นบวกเล็กๆ คือ xywh)
    if len(box1) == 4 and len(box2) == 4:
        # ถ้า box[2] > box[0] → น่าจะเป็น x1y1x2y2
        # ถ้า box[2] < box[0] → ไม่สมเหตุสมผล → น่าจะเป็น xywh
        if box1[2] > box1[0] and box1[3] > box1[1]:
            # x1y1x2y2 format
            x1_1, y1_1, x2_1, y2_1 = box1
            x1_2, y1_2, x2_2, y2_2 = box2
        else:
            # xywh format
            x1_1, y1_1 = box1[0], box1[1]
            x2_1, y2_1 = box1[0] + box1[2], box1[1] + box1[3]
            x1_2, y1_2 = box2[0], box2[1]
            x2_2, y2_2 = box2[0] + box2[2], box2[1] + box2[3]
    else:
        return 0.0
    
    # Intersection
    inter_x1 = max(x1_1, x1_2)
    inter_y1 = max(y1_1, y1_2)
    inter_x2 = min(x2_1, x2_2)
    inter_y2 = min(y2_1, y2_2)
    
    if inter_x2 <= inter_x1 or inter_y2 <= inter_y1:
        return 0.0
    
    inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)
    
    # Union
    area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
    area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
    union_area = area1 + area2 - inter_area
    
    return inter_area / union_area if union_area > 0 else 0.0


# ============================================================================
# Adaptive Confidence Threshold
# ============================================================================
def get_adaptive_threshold(base_threshold: float, 
                           quality_report: ImageQualityReport) -> float:
    """
    ปรับ confidence threshold ตามคุณภาพภาพ
    ภาพคุณภาพต่ำ → ลด threshold ลง เพื่อไม่พลาดรอยโรค (เพิ่ม sensitivity)
    ภาพคุณภาพดี → ใช้ threshold ปกติ
    
    Args:
        base_threshold: Threshold ตั้งต้น (เช่น 0.25)
        quality_report: ผลประเมินคุณภาพ
        
    Returns:
        Adjusted threshold
    """
    quality = quality_report.quality_score
    
    if quality >= 70:
        # ภาพดี — ใช้ threshold ปกติ
        return base_threshold
    elif quality >= 45:
        # ภาพปานกลาง — ลดลงเล็กน้อย
        return max(base_threshold * 0.8, 0.10)
    elif quality >= 25:
        # ภาพแย่ — ลดลงมาก
        return max(base_threshold * 0.6, 0.08)
    else:
        # ภาพแย่มาก — ลดลงมากที่สุด
        return max(base_threshold * 0.5, 0.05)


# ============================================================================
# High-Level API — ใช้ในโค้ดหลัก
# ============================================================================
def bridge_and_detect(image: np.ndarray, detector, 
                      use_multi_pass: bool = True,
                      max_variants: int = 3) -> Tuple[List[Dict[str, Any]], ImageQualityReport]:
    """
    API หลักสำหรับใช้ใน main.py
    ประเมินคุณภาพ → ปรับปรุงภาพ → รัน detection (หลายรอบถ้าจำเป็น) → รวมผล
    
    Args:
        image: BGR image จากกล้อง
        detector: Detector instance (CloudAPIDetector, TFLiteDetector, etc.)
        use_multi_pass: ใช้ multi-pass detection หรือไม่
        max_variants: จำนวน variant สูงสุดในการ detect
        
    Returns:
        (merged_detections, quality_report)
    """
    # 1. ประเมินคุณภาพ
    quality_report = assess_image_quality(image)
    
    # 2. ถ้าภาพคุณภาพดี — ไม่ต้อง multi-pass
    if quality_report.quality_score >= 70 and not use_multi_pass:
        enhanced = enhance_for_detection(image, quality_report=quality_report)
        detections = detector.detect(enhanced)
        return detections, quality_report
    
    # 3. ถ้าภาพคุณภาพปานกลาง-แย่ — ใช้ multi-pass
    if use_multi_pass:
        # สร้าง variants
        variants = generate_detection_variants(image, quality_report, max_variants=max_variants)
        
        # ปรับ threshold ตามคุณภาพ
        original_threshold = getattr(detector, 'conf_threshold', 0.25)
        adaptive_threshold = get_adaptive_threshold(original_threshold, quality_report)
        
        if adaptive_threshold != original_threshold:
            logger.info(f"📉 Adaptive threshold: {original_threshold} → {adaptive_threshold}")
            detector.conf_threshold = adaptive_threshold
        
        # รัน detection บนทุก variant
        all_results = []
        for variant_name, variant_image in variants:
            logger.info(f"   🔍 Detecting on variant: {variant_name}")
            dets = detector.detect(variant_image)
            all_results.append((variant_name, dets))
            logger.info(f"      → {len(dets)} detections")
        
        # Restore original threshold
        detector.conf_threshold = original_threshold
        
        # Merge results
        merged = merge_detections(all_results, iou_threshold=0.4, min_votes=1)
        
        return merged, quality_report
    
    # Single-pass fallback
    enhanced = enhance_for_detection(image, quality_report=quality_report)
    detections = detector.detect(enhanced)
    return detections, quality_report


def bridge_and_detect_multi_angle(images: List[np.ndarray], detector,
                                   use_multi_pass: bool = True,
                                   max_variants: int = 3) -> Dict[str, Any]:
    """
    Multi-angle detection ที่ผ่าน quality bridge
    
    Args:
        images: List of 4 BGR images
        detector: Detector instance
        use_multi_pass: ใช้ multi-pass หรือไม่
        max_variants: จำนวน variant สูงสุดต่อภาพ
        
    Returns:
        Combined detection results (same format as detect_multi_angle)
    """
    angle_names = ["Front", "Left Cheek", "Right Cheek", "Palate/Tongue"]
    all_detections = []
    angle_results = []
    quality_reports = []
    
    logger.info(f"🌉 Quality Bridge: Analyzing {len(images)} images with adaptive enhancement...")
    
    for idx, image in enumerate(images):
        angle_name = angle_names[idx] if idx < len(angle_names) else f"Angle {idx+1}"
        logger.info(f"\n{'='*50}")
        logger.info(f"📸 {angle_name} (Image {idx+1}/{len(images)})")
        logger.info(f"{'='*50}")
        
        # Run bridged detection
        detections, quality_report = bridge_and_detect(
            image, detector,
            use_multi_pass=use_multi_pass,
            max_variants=max_variants
        )
        
        quality_reports.append(quality_report)
        
        angle_result = {
            "angle": angle_name,
            "angle_index": idx,
            "detections": detections,
            "detection_count": len(detections),
            "image_quality": {
                "score": quality_report.quality_score,
                "overall": quality_report.overall_quality,
                "strategy_used": quality_report.recommended_strategy,
                "blur_score": quality_report.blur_score,
                "brightness": quality_report.brightness,
            }
        }
        
        angle_results.append(angle_result)
        all_detections.extend(detections)
    
    # Overall quality
    avg_quality = sum(qr.quality_score for qr in quality_reports) / max(len(quality_reports), 1)
    
    # Use the same severity stats and risk assessment methods
    severity_stats = _calculate_severity_stats(all_detections)
    risk_assessment = _assess_risk(all_detections)
    
    result = {
        "detected": len(all_detections) > 0,
        "total_detections": len(all_detections),
        "angle_results": angle_results,
        "severity_stats": severity_stats,
        "risk_assessment": risk_assessment,
        "model_version": getattr(detector, 'model_version', 'Unknown') if hasattr(detector, 'model_version') else type(detector).__name__,
        "confidence_threshold": getattr(detector, 'conf_threshold', 0.25),
        "quality_bridge": {
            "enabled": True,
            "multi_pass": use_multi_pass,
            "max_variants": max_variants,
            "avg_image_quality": round(avg_quality, 1),
            "per_angle_quality": [
                {"angle": angle_names[i] if i < len(angle_names) else f"Angle {i+1}", 
                 "score": qr.quality_score,
                 "strategy": qr.recommended_strategy}
                for i, qr in enumerate(quality_reports)
            ]
        }
    }
    
    logger.info(f"\n{'='*50}")
    logger.info(f"✅ Quality Bridge Complete: {len(all_detections)} total detections")
    logger.info(f"   Average image quality: {avg_quality:.0f}/100")
    logger.info(f"   Risk Level: {risk_assessment['risk_level']}")
    logger.info(f"{'='*50}")
    
    return result


# ============================================================================
# Utility: Severity & Risk (same as detector but standalone)
# ============================================================================
def _calculate_severity_stats(detections: List[Dict]) -> Dict:
    if not detections:
        return {"critical_count": 0, "high_count": 0, "moderate_count": 0,
                "low_count": 0, "normal_count": 0, "class_distribution": {}}
    
    stats = {
        "critical_count": sum(1 for d in detections if d.get("priority") == "CRITICAL"),
        "high_count": sum(1 for d in detections if d.get("priority") == "HIGH"),
        "moderate_count": sum(1 for d in detections if d.get("priority") == "MODERATE"),
        "low_count": sum(1 for d in detections if d.get("priority") == "LOW"),
        "normal_count": sum(1 for d in detections if d.get("priority") == "NORMAL"),
        "class_distribution": {}
    }
    for det in detections:
        cn = det.get("class", "Unknown")
        stats["class_distribution"][cn] = stats["class_distribution"].get(cn, 0) + 1
    return stats


def _assess_risk(detections: List[Dict]) -> Dict:
    if not detections:
        return {"risk_level": "Low", "risk_score": 0,
                "recommendation": "ไม่พบความผิดปกติ - สุขภาพช่องปากดีมาก"}
    
    max_severity = max((d.get("severity", 0) for d in detections), default=0)
    avg_severity = sum(d.get("severity", 0) for d in detections) / len(detections)
    has_cancer = any("cancer" in d.get("class", "").lower() for d in detections)
    has_ulcer = any("ulcer" in d.get("class", "").lower() for d in detections)
    
    if has_cancer or max_severity >= 5:
        return {"risk_level": "High", "risk_score": 85 + min(len(detections) * 3, 15),
                "recommendation": "⚠️ พบความผิดปกติร้ายแรง - กรุณาพบแพทย์ทันที",
                "max_severity": max_severity, "avg_severity": round(avg_severity, 2)}
    elif has_ulcer or max_severity >= 3:
        return {"risk_level": "Medium", "risk_score": 50 + min(len(detections) * 5, 30),
                "recommendation": "พบความผิดปกติปานกลาง - แนะนำให้พบแพทย์",
                "max_severity": max_severity, "avg_severity": round(avg_severity, 2)}
    else:
        return {"risk_level": "Low", "risk_score": 10 + min(len(detections) * 5, 20),
                "recommendation": "พบความผิดปกติเล็กน้อย - สังเกตอาการต่อไป",
                "max_severity": max_severity, "avg_severity": round(avg_severity, 2)}
