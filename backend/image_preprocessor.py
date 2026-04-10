"""
Image Preprocessor for Smart Oral Station
Enhances image quality before AI detection
"""

import numpy as np
import logging
from typing import Tuple, Optional
from pathlib import Path

try:
    import cv2
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False

logger = logging.getLogger(__name__)


class ImagePreprocessor:
    """
    Image preprocessing pipeline for oral health detection
    
    Features:
    - Noise reduction (denoising)
    - Contrast enhancement (CLAHE)
    - Sharpening
    - Color correction
    - Resolution optimization
    - Advanced mode for severely blurred images
    """
    
    def __init__(self, 
                 target_size: Optional[Tuple[int, int]] = None,
                 denoise: bool = True,
                 enhance_contrast: bool = True,
                 sharpen: bool = True,
                 color_correct: bool = True,
                 advanced_mode: bool = False):
        """
        Initialize image preprocessor
        
        Args:
            target_size: Target resolution (width, height), None to keep original
            denoise: Apply denoising
            enhance_contrast: Apply CLAHE contrast enhancement
            sharpen: Apply sharpening filter
            color_correct: Apply color correction for medical imaging
            advanced_mode: Use aggressive enhancement for blurred images
        """
        self.target_size = target_size
        self.denoise = denoise
        self.enhance_contrast = enhance_contrast
        self.sharpen = sharpen
        self.color_correct = color_correct
        self.advanced_mode = advanced_mode
        
        if not HAS_OPENCV:
            logger.warning("⚠️  OpenCV not available, preprocessing will be limited")
        
        logger.info("🎨 Image Preprocessor initialized")
        logger.info(f"   Target size: {target_size if target_size else 'Original'}")
        logger.info(f"   Denoise: {denoise}")
        logger.info(f"   Enhance contrast: {enhance_contrast}")
        logger.info(f"   Sharpen: {sharpen}")
        logger.info(f"   Color correction: {color_correct}")
        logger.info(f"   Advanced mode: {advanced_mode} {'⚡ (For blurred images)' if advanced_mode else ''}")
    
    def preprocess(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        Apply full preprocessing pipeline
        
        Args:
            image: Input image (BGR format from OpenCV)
            verbose: Log detailed information
            
        Returns:
            Preprocessed image
        """
        if not HAS_OPENCV:
            logger.warning("⚠️  OpenCV not available, returning original image")
            return image
        
        if verbose:
            logger.info(f"📸 Processing image: {image.shape}")
        
        processed = image.copy()
        
        # Use advanced enhancement for blurred images
        if self.advanced_mode:
            if verbose:
                logger.info("⚡ Using ADVANCED enhancement mode")
            try:
                from advanced_enhancer import get_advanced_enhancer
                enhancer = get_advanced_enhancer()
                processed = enhancer.enhance_blurred_image(processed, verbose=verbose)
                return processed
            except ImportError:
                logger.warning("⚠️  Advanced enhancer not available, using standard mode")
        
        # Standard preprocessing pipeline
        # 1. Resize if needed
        if self.target_size:
            processed = self._resize_image(processed, verbose)
        
        # 2. Denoise to reduce noise from camera sensor
        if self.denoise:
            processed = self._denoise_image(processed, verbose)
        
        # 3. Enhance contrast for better feature visibility
        if self.enhance_contrast:
            processed = self._enhance_contrast(processed, verbose)
        
        # 4. Sharpen to improve edge definition
        if self.sharpen:
            processed = self._sharpen_image(processed, verbose)
        
        # 5. Color correction for medical imaging
        if self.color_correct:
            processed = self._color_correct(processed, verbose)
        
        if verbose:
            logger.info("✅ Preprocessing complete")
        
        return processed
    
    def _resize_image(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """Resize image to target size with high-quality interpolation"""
        if self.target_size is None:
            return image
        
        current_size = (image.shape[1], image.shape[0])  # (width, height)
        
        if current_size == self.target_size:
            return image
        
        # Use LANCZOS for downsampling, LINEAR for upsampling
        if current_size[0] > self.target_size[0] or current_size[1] > self.target_size[1]:
            interpolation = cv2.INTER_LANCZOS4
            method = "LANCZOS4"
        else:
            interpolation = cv2.INTER_LINEAR
            method = "LINEAR"
        
        resized = cv2.resize(image, self.target_size, interpolation=interpolation)
        
        if verbose:
            logger.info(f"   ↔️  Resized: {current_size} → {self.target_size} ({method})")
        
        return resized
    
    def _denoise_image(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        Apply Fast Non-Local Means Denoising
        Reduces noise while preserving edges and details
        
        Note: Uses faster settings optimized for real-time processing
        """
        # Use fastNlMeansDenoisingColored for color images
        # Optimized parameters for speed vs quality balance:
        # - h: filter strength (7 = fast, 10 = balanced, 15 = high quality)
        # - templateWindowSize: 7 (default, good balance)
        # - searchWindowSize: 15 (reduced from 21 for speed)
        denoised = cv2.fastNlMeansDenoisingColored(
            image,
            None,
            h=7,            # Reduced for faster processing
            hColor=7,       # Reduced for faster processing
            templateWindowSize=7,
            searchWindowSize=15  # Reduced for 2-3x speed improvement
        )
        
        if verbose:
            logger.info("   🔇 Denoising applied (Fast Non-Local Means)")
        
        return denoised
    
    def _enhance_contrast(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
        Improves local contrast without over-amplifying noise
        """
        # Convert to LAB color space
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        
        # Apply CLAHE to L channel (luminance)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l_enhanced = clahe.apply(l)
        
        # Merge channels and convert back to BGR
        lab_enhanced = cv2.merge([l_enhanced, a, b])
        enhanced = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)
        
        if verbose:
            logger.info("   ✨ Contrast enhanced (CLAHE)")
        
        return enhanced
    
    def _sharpen_image(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        Apply unsharp masking for image sharpening
        Enhances edges and fine details
        """
        # Create Gaussian blur
        blurred = cv2.GaussianBlur(image, (0, 0), 3.0)
        
        # Unsharp masking: original + (original - blurred) * amount
        # amount = 1.5 means add 150% of the difference
        sharpened = cv2.addWeighted(image, 1.5, blurred, -0.5, 0)
        
        if verbose:
            logger.info("   🔪 Sharpening applied (Unsharp Mask)")
        
        return sharpened
    
    def _color_correct(self, image: np.ndarray, verbose: bool = False) -> np.ndarray:
        """
        Apply color correction optimized for oral health imaging
        Enhances reds and pinks (tissue colors) while maintaining natural appearance
        """
        # Convert to float for processing
        img_float = image.astype(np.float32)
        
        # Slight boost to red channel (oral tissues)
        img_float[:, :, 2] = np.clip(img_float[:, :, 2] * 1.1, 0, 255)
        
        # Slight reduction in blue channel (often noisy in medical imaging)
        img_float[:, :, 0] = np.clip(img_float[:, :, 0] * 0.95, 0, 255)
        
        # Convert back to uint8
        corrected = img_float.astype(np.uint8)
        
        if verbose:
            logger.info("   🎨 Color correction applied")
        
        return corrected
    
    def save_comparison(self, original: np.ndarray, processed: np.ndarray, 
                       output_path: str = "preprocessing_comparison.jpg"):
        """
        Save side-by-side comparison of original and processed images
        
        Args:
            original: Original image
            processed: Processed image
            output_path: Output file path
        """
        if not HAS_OPENCV:
            logger.warning("⚠️  Cannot save comparison without OpenCV")
            return
        
        # Resize images to same size if different
        h1, w1 = original.shape[:2]
        h2, w2 = processed.shape[:2]
        
        if (h1, w1) != (h2, w2):
            processed = cv2.resize(processed, (w1, h1))
        
        # Create side-by-side comparison
        comparison = np.hstack([original, processed])
        
        # Add labels
        cv2.putText(comparison, "Original", (20, 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(comparison, "Processed", (w1 + 20, 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        # Save
        cv2.imwrite(output_path, comparison)
        logger.info(f"💾 Comparison saved to: {output_path}")


# Singleton instance
_preprocessor_instance = None


def get_preprocessor(
    target_size: Optional[Tuple[int, int]] = None,
    denoise: bool = True,
    enhance_contrast: bool = True,
    sharpen: bool = True,
    color_correct: bool = True,
    advanced_mode: bool = False
) -> ImagePreprocessor:
    """
    Get or create ImagePreprocessor singleton
    
    Args:
        target_size: Target resolution (width, height)
        denoise: Apply denoising
        enhance_contrast: Apply CLAHE contrast enhancement
        sharpen: Apply sharpening filter
        color_correct: Apply color correction
        advanced_mode: Use aggressive enhancement for blurred images
        
    Returns:
        ImagePreprocessor instance
    """
    global _preprocessor_instance
    
    if _preprocessor_instance is None:
        _preprocessor_instance = ImagePreprocessor(
            target_size=target_size,
            denoise=denoise,
            enhance_contrast=enhance_contrast,
            sharpen=sharpen,
            color_correct=color_correct,
            advanced_mode=advanced_mode
        )
    
    return _preprocessor_instance


if __name__ == "__main__":
    # Test preprocessing
    import sys
    
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        
        if not Path(image_path).exists():
            print(f"❌ Image not found: {image_path}")
            sys.exit(1)
        
        # Load image
        image = cv2.imread(image_path)
        print(f"📸 Loaded image: {image.shape}")
        
        # Create preprocessor
        preprocessor = ImagePreprocessor(
            target_size=None,  # Keep original size
            denoise=True,
            enhance_contrast=True,
            sharpen=True,
            color_correct=True
        )
        
        # Process
        print("🔄 Processing...")
        processed = preprocessor.preprocess(image, verbose=True)
        
        # Save comparison
        preprocessor.save_comparison(original, processed)
        print("✅ Done!")
    else:
        print("Usage: python image_preprocessor.py <image_path>")
