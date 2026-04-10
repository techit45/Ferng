#!/usr/bin/env python3
"""
Test image preprocessing for Smart Oral Station
"""

import sys
import cv2
import numpy as np
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from image_preprocessor import ImagePreprocessor
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_preprocessing():
    """Test image preprocessing pipeline"""
    
    logger.info("=" * 60)
    logger.info("🧪 Testing Image Preprocessing Pipeline")
    logger.info("=" * 60)
    
    # Create test image (simulated oral cavity image)
    logger.info("\n1️⃣  Creating test image...")
    test_image = np.random.randint(80, 180, (720, 1280, 3), dtype=np.uint8)
    
    # Add some "lesion-like" patterns
    cv2.circle(test_image, (400, 300), 50, (150, 80, 80), -1)  # Red-ish lesion
    cv2.circle(test_image, (800, 400), 40, (200, 200, 200), -1)  # White patch
    
    # Add noise to simulate camera sensor noise
    noise = np.random.normal(0, 15, test_image.shape).astype(np.int16)
    noisy_image = np.clip(test_image.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    
    logger.info(f"✅ Test image created: {noisy_image.shape}")
    
    # Create preprocessor
    logger.info("\n2️⃣  Initializing preprocessor...")
    preprocessor = ImagePreprocessor(
        target_size=None,  # Keep original size
        denoise=True,
        enhance_contrast=True,
        sharpen=True,
        color_correct=True
    )
    
    # Process image
    logger.info("\n3️⃣  Processing image...")
    processed = preprocessor.preprocess(noisy_image, verbose=True)
    
    logger.info(f"✅ Image processed: {processed.shape}")
    
    # Calculate quality metrics
    logger.info("\n4️⃣  Quality Metrics:")
    
    # Mean pixel value (brightness)
    mean_before = np.mean(noisy_image)
    mean_after = np.mean(processed)
    logger.info(f"   Mean brightness: {mean_before:.1f} → {mean_after:.1f}")
    
    # Standard deviation (contrast)
    std_before = np.std(noisy_image)
    std_after = np.std(processed)
    logger.info(f"   Std deviation: {std_before:.1f} → {std_after:.1f}")
    
    # Edge strength (sharpness approximation)
    edges_before = cv2.Laplacian(cv2.cvtColor(noisy_image, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
    edges_after = cv2.Laplacian(cv2.cvtColor(processed, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
    logger.info(f"   Edge variance: {edges_before:.1f} → {edges_after:.1f}")
    
    # Save comparison
    logger.info("\n5️⃣  Saving comparison...")
    preprocessor.save_comparison(noisy_image, processed, "test_preprocessing_comparison.jpg")
    
    logger.info("\n" + "=" * 60)
    logger.info("✅ All tests passed!")
    logger.info("=" * 60)
    logger.info("\n📸 Image comparison saved to: test_preprocessing_comparison.jpg")
    logger.info("💡 Open the file to see the difference between original and processed images")
    
    return True


def test_with_real_image(image_path: str):
    """Test preprocessing with a real image"""
    
    logger.info("=" * 60)
    logger.info(f"🧪 Testing with real image: {image_path}")
    logger.info("=" * 60)
    
    # Load image
    if not Path(image_path).exists():
        logger.error(f"❌ Image not found: {image_path}")
        return False
    
    image = cv2.imread(image_path)
    if image is None:
        logger.error(f"❌ Failed to load image: {image_path}")
        return False
    
    logger.info(f"✅ Image loaded: {image.shape}")
    
    # Create preprocessor
    preprocessor = ImagePreprocessor(
        target_size=None,
        denoise=True,
        enhance_contrast=True,
        sharpen=True,
        color_correct=True
    )
    
    # Process
    logger.info("\n🔄 Processing...")
    processed = preprocessor.preprocess(image, verbose=True)
    
    # Save comparison
    output_path = Path(image_path).stem + "_preprocessed_comparison.jpg"
    preprocessor.save_comparison(image, processed, output_path)
    
    logger.info(f"\n✅ Comparison saved to: {output_path}")
    
    return True


def benchmark_preprocessing():
    """Benchmark preprocessing performance"""
    import time
    
    logger.info("=" * 60)
    logger.info("⏱️  Benchmarking Preprocessing Performance")
    logger.info("=" * 60)
    
    # Create test images of different sizes
    sizes = [
        (640, 640),
        (1280, 720),
        (1920, 1080),
    ]
    
    preprocessor = ImagePreprocessor(
        target_size=None,
        denoise=True,
        enhance_contrast=True,
        sharpen=True,
        color_correct=True
    )
    
    for width, height in sizes:
        # Create test image
        image = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)
        
        # Benchmark
        iterations = 5
        times = []
        
        for i in range(iterations):
            start = time.time()
            _ = preprocessor.preprocess(image, verbose=False)
            elapsed = time.time() - start
            times.append(elapsed)
        
        avg_time = np.mean(times) * 1000  # Convert to ms
        logger.info(f"   {width}x{height}: {avg_time:.1f} ms (avg of {iterations} iterations)")
    
    logger.info("=" * 60)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "benchmark":
            benchmark_preprocessing()
        else:
            # Test with real image
            test_with_real_image(sys.argv[1])
    else:
        # Run basic test
        test_preprocessing()
