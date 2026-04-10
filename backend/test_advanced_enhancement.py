#!/usr/bin/env python3
"""
Test advanced image enhancement for blurred images
ทดสอบการแก้ไขภาพเบลอ
"""

import sys
import cv2
import numpy as np
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from advanced_enhancer import AdvancedImageEnhancer
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_with_blurred_image(image_path: str):
    """Test advanced enhancement with a blurred image"""
    
    logger.info("=" * 70)
    logger.info(f"🔧 Testing Advanced Enhancement: {image_path}")
    logger.info("=" * 70)
    
    # Load image
    if not Path(image_path).exists():
        logger.error(f"❌ Image not found: {image_path}")
        return False
    
    image = cv2.imread(image_path)
    if image is None:
        logger.error(f"❌ Failed to load image: {image_path}")
        return False
    
    logger.info(f"✅ Image loaded: {image.shape}")
    
    # Create enhancer
    enhancer = AdvancedImageEnhancer()
    
    # Process
    logger.info("\n🔄 Applying advanced enhancement...")
    enhanced = enhancer.enhance_blurred_image(image, verbose=True)
    
    # Calculate quality metrics
    logger.info("\n📊 Quality Comparison:")
    
    # Sharpness (Laplacian variance)
    gray_before = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray_after = cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY)
    
    sharpness_before = cv2.Laplacian(gray_before, cv2.CV_64F).var()
    sharpness_after = cv2.Laplacian(gray_after, cv2.CV_64F).var()
    
    logger.info(f"   Sharpness: {sharpness_before:.1f} → {sharpness_after:.1f} "
                f"(+{((sharpness_after/sharpness_before - 1) * 100):.1f}%)")
    
    # Brightness
    brightness_before = np.mean(image)
    brightness_after = np.mean(enhanced)
    logger.info(f"   Brightness: {brightness_before:.1f} → {brightness_after:.1f}")
    
    # Contrast
    contrast_before = np.std(image)
    contrast_after = np.std(enhanced)
    logger.info(f"   Contrast: {contrast_before:.1f} → {contrast_after:.1f} "
                f"(+{((contrast_after/contrast_before - 1) * 100):.1f}%)")
    
    # Save comparison
    logger.info("\n💾 Saving comparison...")
    
    # Resize to same size if needed
    h1, w1 = image.shape[:2]
    h2, w2 = enhanced.shape[:2]
    
    if (h1, w1) != (h2, w2):
        enhanced = cv2.resize(enhanced, (w1, h1))
    
    # Create side-by-side comparison
    comparison = np.hstack([image, enhanced])
    
    # Add labels
    cv2.putText(comparison, "Original (Blurred)", (20, 50),
               cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
    cv2.putText(comparison, "Enhanced", (w1 + 20, 50),
               cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 3)
    
    # Save
    output_path = Path(image_path).stem + "_ENHANCED_comparison.jpg"
    cv2.imwrite(output_path, comparison)
    
    logger.info(f"✅ Comparison saved to: {output_path}")
    
    # Also save enhanced only
    enhanced_path = Path(image_path).stem + "_ENHANCED.jpg"
    cv2.imwrite(enhanced_path, enhanced)
    logger.info(f"✅ Enhanced image saved to: {enhanced_path}")
    
    logger.info("\n" + "=" * 70)
    logger.info("✅ Enhancement complete!")
    logger.info("=" * 70)
    logger.info(f"\n📸 Open '{output_path}' to compare")
    logger.info("💡 Left = Original (blurred), Right = Enhanced (sharper)")
    
    return True


def create_test_blurred_image():
    """Create a test blurred image"""
    logger.info("=" * 70)
    logger.info("🧪 Creating test blurred image...")
    logger.info("=" * 70)
    
    # Create a test image with patterns
    img = np.zeros((720, 1280, 3), dtype=np.uint8)
    
    # Add gradient background
    for i in range(720):
        img[i, :] = [int(100 + i * 0.1), int(120 + i * 0.05), int(140 - i * 0.1)]
    
    # Add some patterns (simulated oral tissues)
    cv2.circle(img, (400, 300), 80, (150, 100, 100), -1)  # Red-ish lesion
    cv2.circle(img, (800, 400), 60, (200, 180, 180), -1)  # Pink tissue
    cv2.rectangle(img, (600, 200), (700, 350), (180, 150, 150), -1)
    
    # Add text
    cv2.putText(img, "Test Pattern", (100, 100), 
               cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
    
    # Apply strong blur to simulate out-of-focus
    blurred = cv2.GaussianBlur(img, (31, 31), 10)
    
    # Add noise
    noise = np.random.normal(0, 20, blurred.shape).astype(np.int16)
    blurred = np.clip(blurred.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    
    # Save
    test_path = "test_blurred_image.jpg"
    cv2.imwrite(test_path, blurred)
    
    logger.info(f"✅ Test blurred image created: {test_path}")
    logger.info(f"   Resolution: {blurred.shape}")
    logger.info(f"   Blur: Gaussian (31x31, sigma=10)")
    logger.info(f"   Noise: Added (sigma=20)")
    
    logger.info("\n" + "=" * 70)
    logger.info("Now testing enhancement...")
    logger.info("=" * 70 + "\n")
    
    return test_path


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Test with provided image
        image_path = sys.argv[1]
        test_with_blurred_image(image_path)
    else:
        # Create test image and enhance it
        test_path = create_test_blurred_image()
        test_with_blurred_image(test_path)
        
        logger.info("\n" + "=" * 70)
        logger.info("📝 Usage with your own image:")
        logger.info(f"   python {sys.argv[0]} path/to/your/blurred/image.jpg")
        logger.info("=" * 70)
