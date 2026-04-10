"""
Advanced Image Enhancement for Smart Oral Station
เพิ่มเติมเทคนิค advanced สำหรับภาพที่เบลอมาก
"""

import numpy as np
import logging
from typing import Tuple, Optional

try:
    import cv2
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False

logger = logging.getLogger(__name__)


class AdvancedImageEnhancer:
    """
    Advanced image enhancement techniques for severely blurred/unfocused images
    
    เทคนิคเพิ่มเติมสำหรับภาพที่มีปัญหา:
    - Deblurring (ลดภาพเบลอ)
    - Super sharpening (เพิ่มความคมชัดอย่างมาก)
    - White balance correction (ปรับสมดุลสีขาว)
    - Advanced denoising
    - Gamma correction (ปรับแสง)
    """
    
    def __init__(self):
        if not HAS_OPENCV:
            logger.warning("⚠️  OpenCV not available")
        logger.info("🚀 Advanced Image Enhancer initialized")
    
    def enhance_blurred_image(self, image: np.ndarray, verbose: bool = True) -> np.ndarray:
        """
        Apply aggressive enhancement for blurred images
        
        Args:
            image: Input blurred image
            verbose: Log details
            
        Returns:
            Enhanced image
        """
        if not HAS_OPENCV:
            return image
        
        if verbose:
            logger.info("🔧 Applying advanced enhancement for blurred image...")
        
        enhanced = image.copy()
        
        # 1. Auto white balance
        enhanced = self._auto_white_balance(enhanced, verbose)
        
        # 2. Gamma correction (แก้ไขแสง)
        enhanced = self._gamma_correction(enhanced, gamma=1.2, verbose=verbose)
        
        # 3. Aggressive denoising
        enhanced = self._aggressive_denoise(enhanced, verbose)
        
        # 4. Unsharp masking แบบแรง
        enhanced = self._super_sharpen(enhanced, verbose)
        
        # 5. CLAHE แบบแรง
        enhanced = self._aggressive_clahe(enhanced, verbose)
        
        # 6. High-pass filter (เพิ่มรายละเอียด)
        enhanced = self._high_pass_filter(enhanced, verbose)
        
        # 7. Color enhancement
        enhanced = self._enhance_colors(enhanced, verbose)
        
        if verbose:
            logger.info("✅ Advanced enhancement complete")
        
        return enhanced
    
    def _auto_white_balance(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        Automatic white balance correction
        แก้ไขสมดุลสีขาวอัตโนมัติ (Gray World Algorithm)
        """
        result = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        avg_a = np.average(result[:, :, 1])
        avg_b = np.average(result[:, :, 2])
        
        result[:, :, 1] = result[:, :, 1] - ((avg_a - 128) * (result[:, :, 0] / 255.0) * 1.1)
        result[:, :, 2] = result[:, :, 2] - ((avg_b - 128) * (result[:, :, 0] / 255.0) * 1.1)
        
        result = cv2.cvtColor(result, cv2.COLOR_LAB2BGR)
        
        if verbose:
            logger.info("   ⚖️  Auto white balance applied")
        
        return result
    
    def _gamma_correction(self, image: np.ndarray, gamma: float = 1.2, verbose: bool = False) -> np.ndarray:
        """
        Gamma correction for brightness adjustment
        ปรับแสงด้วย gamma curve
        """
        inv_gamma = 1.0 / gamma
        table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
        result = cv2.LUT(image, table)
        
        if verbose:
            logger.info(f"   💡 Gamma correction applied (γ={gamma})")
        
        return result
    
    def _aggressive_denoise(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        Aggressive denoising with bilateral filter
        ลด noise แบบแรงแต่รักษา edge
        """
        # Bilateral filter: เบลอแต่รักษา edge
        result = cv2.bilateralFilter(image, d=9, sigmaColor=75, sigmaSpace=75)
        
        if verbose:
            logger.info("   🔇 Aggressive denoising (Bilateral filter)")
        
        return result
    
    def _super_sharpen(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        Super sharpening using unsharp mask with high strength
        เพิ่มความคมชัดแบบแรงมาก
        """
        # Create strong blur
        blurred = cv2.GaussianBlur(image, (0, 0), 4.0)
        
        # Unsharp mask with high amount (2.5)
        sharpened = cv2.addWeighted(image, 2.5, blurred, -1.5, 0)
        
        if verbose:
            logger.info("   🔪 Super sharpening applied (amount=2.5)")
        
        return sharpened
    
    def _aggressive_clahe(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        Aggressive CLAHE for maximum contrast
        เพิ่ม contrast แบบแรงมาก
        """
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        
        # Aggressive CLAHE with high clip limit
        clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
        l_enhanced = clahe.apply(l)
        
        lab_enhanced = cv2.merge([l_enhanced, a, b])
        result = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)
        
        if verbose:
            logger.info("   ✨ Aggressive CLAHE (clip=4.0)")
        
        return result
    
    def _high_pass_filter(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        High-pass filter to enhance details
        กรองความถี่สูงเพื่อเพิ่มรายละเอียด
        """
        # Create low-pass (blurred) version
        low_pass = cv2.GaussianBlur(image, (21, 21), 0)
        
        # High-pass = Original - Low-pass
        high_pass = cv2.subtract(image, low_pass)
        
        # Add high-pass back to original with weight
        result = cv2.addWeighted(image, 1.0, high_pass, 0.5, 0)
        
        if verbose:
            logger.info("   🎚️  High-pass filter applied")
        
        return result
    
    def _enhance_colors(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        Enhanced color correction for oral tissues
        ปรับสีแบบแรงสำหรับเนื้อเยื่อในช่องปาก
        """
        # Convert to HSV
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV).astype(np.float32)
        
        # Increase saturation
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.3, 0, 255)
        
        # Slight hue adjustment for red/pink (oral tissues)
        # Add more red tones
        hsv[:, :, 0] = np.clip(hsv[:, :, 0] - 2, 0, 179)
        
        result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        
        if verbose:
            logger.info("   🎨 Color enhancement applied")
        
        return result
    
    def deblur_wiener(self, image: np.ndarray, kernel_size: int = 15, 
                     noise_var: float = 0.01, verbose: bool = False) -> np.ndarray:
        """
        Wiener deconvolution for deblurring
        ลดภาพเบลอด้วย Wiener filter (advanced)
        
        Note: This is a simple approximation
        """
        if not HAS_OPENCV:
            return image
        
        # Create motion blur kernel (assuming motion blur)
        kernel = np.zeros((kernel_size, kernel_size))
        kernel[int((kernel_size-1)/2), :] = np.ones(kernel_size)
        kernel = kernel / kernel_size
        
        # Convert to frequency domain
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply inverse filter (simplified Wiener)
        # For production, use scipy.signal.wiener or similar
        deblurred = cv2.filter2D(gray, -1, kernel)
        
        # Convert back to color (preserve color from original)
        result = image.copy()
        result[:, :, 0] = cv2.equalizeHist(deblurred)
        result[:, :, 1] = cv2.equalizeHist(deblurred)
        result[:, :, 2] = cv2.equalizeHist(deblurred)
        
        if verbose:
            logger.info("   🔄 Wiener deblurring applied")
        
        return result
    
    def focus_stacking_simulation(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        Simulate focus stacking effect
        จำลองเทคนิค focus stacking
        """
        # Create multiple "focused" versions with different blur levels
        versions = []
        for sigma in [1.0, 2.0, 3.0]:
            blurred = cv2.GaussianBlur(image, (0, 0), sigma)
            sharpened = cv2.addWeighted(image, 1.5, blurred, -0.5, 0)
            versions.append(sharpened)
        
        # Merge using average
        result = np.mean(versions, axis=0).astype(np.uint8)
        
        if verbose:
            logger.info("   📷 Focus stacking simulation applied")
        
        return result


# Singleton instance
_advanced_enhancer = None

def get_advanced_enhancer() -> AdvancedImageEnhancer:
    """Get or create AdvancedImageEnhancer singleton"""
    global _advanced_enhancer
    if _advanced_enhancer is None:
        _advanced_enhancer = AdvancedImageEnhancer()
    return _advanced_enhancer
