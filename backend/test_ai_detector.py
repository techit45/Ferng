"""
Test ONNX AI Detector
ทดสอบการทำงานของโมเดล ONNX กับภาพตัวอย่าง
"""

import cv2
import numpy as np
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).parent))

from ai_detector import get_detector


def create_test_image():
    """สร้างภาพทดสอบ"""
    # สร้างภาพสีน้ำเงิน (เลียนแบบช่องปาก)
    image = np.zeros((720, 1280, 3), dtype=np.uint8)
    image[:] = (180, 120, 100)  # BGR: สีชมพูอมม่วง
    
    # วงกลมใหญ่ (ช่องปาก)
    cv2.circle(image, (640, 360), 300, (200, 150, 130), -1)
    
    # เส้นกลาง (ลิ้น)
    cv2.ellipse(image, (640, 450), (80, 150), 0, 0, 360, (220, 160, 140), -1)
    
    # จุดสีขาว (เลียนแบบ lesion)
    cv2.circle(image, (500, 300), 40, (240, 240, 240), -1)
    
    # จุดแดง (เลียนแบบ ulcer)
    cv2.circle(image, (750, 350), 35, (60, 60, 200), -1)
    
    return image


def test_detector():
    """ทดสอบ detector"""
    print("=" * 60)
    print("🧪 Testing ONNX AI Detector")
    print("=" * 60)
    
    # ตรวจสอบว่ามีโมเดลหรือไม่
    model_path = Path("backend/models/best.onnx")
    if not model_path.exists():
        print("\n⚠️  Model file not found!")
        print(f"   Expected at: {model_path.absolute()}")
        print("\n💡 วิธีแก้:")
        print("   1. วางไฟล์ 'best.onnx' ในโฟลเดอร์ backend/models/")
        print("   2. ตรวจสอบชื่อไฟล์ให้ถูกต้อง")
        print("\n   ระบบจะใช้ Mock Detection แทนในตอนนี้")
        return False
    
    print(f"\n✅ Model found at: {model_path.absolute()}")
    
    try:
        # โหลดโมเดล
        print("\n📦 Loading ONNX model...")
        detector = get_detector(
            model_path=str(model_path),
            conf_threshold=0.5
        )
        print("✅ Model loaded successfully!")
        
        # สร้างภาพทดสอบ
        print("\n🖼️  Creating test image...")
        test_image = create_test_image()
        print(f"   Image shape: {test_image.shape}")
        
        # ทดสอบการ detect
        print("\n🔍 Running detection...")
        detections = detector.detect(test_image)
        
        print(f"\n📊 Detection Results:")
        print(f"   Total detections: {len(detections)}")
        
        if len(detections) > 0:
            print("\n   Detected objects:")
            for i, det in enumerate(detections, 1):
                print(f"\n   {i}. {det['class']}")
                print(f"      Confidence: {det['score']:.2%}")
                print(f"      BBox: {det['bbox']}")
                print(f"      Priority: {det['priority']}")
                print(f"      Description: {det['description']}")
        else:
            print("\n   ℹ️  No objects detected (อาจเป็นเพราะภาพทดสอบไม่มี lesion จริง)")
        
        # ทดสอบการวิเคราะห์หลายภาพ
        print("\n" + "=" * 60)
        print("🔍 Testing Multi-Angle Detection (4 images)")
        print("=" * 60)
        
        # สร้างภาพ 4 มุม
        images = [create_test_image() for _ in range(4)]
        
        print("\n📸 Analyzing 4 test images...")
        multi_result = detector.detect_multi_angle(images)
        
        print(f"\n📊 Multi-Angle Results:")
        print(f"   Total detections: {multi_result['total_detections']}")
        print(f"   Risk Level: {multi_result['risk_assessment']['risk_level']}")
        print(f"   Risk Score: {multi_result['risk_assessment']['risk_score']}")
        
        severity_stats = multi_result['severity_stats']
        print(f"\n   Severity Breakdown:")
        print(f"      Critical: {severity_stats['critical_count']}")
        print(f"      High: {severity_stats['high_count']}")
        print(f"      Moderate: {severity_stats['moderate_count']}")
        print(f"      Low: {severity_stats['low_count']}")
        
        if severity_stats['class_distribution']:
            print(f"\n   Class Distribution:")
            for class_name, count in severity_stats['class_distribution'].items():
                print(f"      {class_name}: {count}")
        
        print(f"\n   Recommendation:")
        print(f"      {multi_result['risk_assessment']['recommendation']}")
        
        # ทดสอบการวาด bounding boxes
        print("\n🎨 Drawing detections on test image...")
        result_image = detector.draw_detections(test_image, detections)
        
        # บันทึกผลลัพธ์
        output_dir = Path("backend/test_outputs")
        output_dir.mkdir(exist_ok=True)
        
        output_path = output_dir / "test_detection_result.jpg"
        cv2.imwrite(str(output_path), result_image)
        print(f"✅ Result saved to: {output_path.absolute()}")
        
        print("\n" + "=" * 60)
        print("✅ All tests passed!")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n🚀 Smart Oral Station - ONNX Detector Test\n")
    
    success = test_detector()
    
    if success:
        print("\n✅ โมเดลพร้อมใช้งาน! คุณสามารถรันระบบได้เลย:")
        print("   ./start_web_ui.sh")
    else:
        print("\n⚠️  โมเดลยังไม่พร้อม - ระบบจะใช้ Mock Detection")
        print("   วางไฟล์ best.onnx ใน backend/models/ แล้วลองอีกครั้ง")
    
    print()
