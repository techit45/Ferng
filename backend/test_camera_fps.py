#!/usr/bin/env python3
"""
Test camera settings and FPS
ทดสอบการตั้งค่ากล้องและ FPS
"""

import cv2
import time
import sys

def test_camera_fps():
    """Test camera FPS and settings"""
    
    print("=" * 70)
    print("📹 Testing Camera Settings and FPS")
    print("=" * 70)
    
    # Find camera
    camera_id = None
    print("\n🔍 Searching for camera...")
    
    for idx in list(range(19, 26)) + list(range(0, 6)):
        try:
            cap = cv2.VideoCapture(idx, cv2.CAP_V4L2)
            if cap.isOpened():
                ret, frame = cap.read()
                if ret and frame is not None:
                    camera_id = idx
                    print(f"✅ Found camera at index {idx}")
                    cap.release()
                    break
                cap.release()
        except:
            continue
    
    if camera_id is None:
        print("❌ No camera found!")
        return False
    
    # Open camera
    print(f"\n📷 Opening camera {camera_id}...")
    cap = cv2.VideoCapture(camera_id, cv2.CAP_V4L2)
    
    if not cap.isOpened():
        print("❌ Failed to open camera")
        return False
    
    # Set properties
    print("\n⚙️  Setting camera properties...")
    
    # Resolution
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    cap.set(cv2.CAP_PROP_FPS, 30)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M','J','P','G'))
    
    # Quality settings
    cap.set(cv2.CAP_PROP_AUTOFOCUS, 1)
    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
    cap.set(cv2.CAP_PROP_EXPOSURE, -7)
    cap.set(cv2.CAP_PROP_BRIGHTNESS, 100)
    cap.set(cv2.CAP_PROP_CONTRAST, 40)
    cap.set(cv2.CAP_PROP_SATURATION, 65)
    cap.set(cv2.CAP_PROP_SHARPNESS, 130)
    cap.set(cv2.CAP_PROP_GAIN, 0)
    cap.set(cv2.CAP_PROP_AUTO_WB, 1)
    
    # Get actual values
    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    actual_fps = cap.get(cv2.CAP_PROP_FPS)
    actual_exposure = cap.get(cv2.CAP_PROP_EXPOSURE)
    actual_brightness = cap.get(cv2.CAP_PROP_BRIGHTNESS)
    
    print(f"\n📊 Camera Settings:")
    print(f"   Resolution: {actual_width}x{actual_height}")
    print(f"   FPS (reported): {actual_fps}")
    print(f"   Exposure: {actual_exposure}")
    print(f"   Brightness: {actual_brightness}")
    
    # Test FPS
    print(f"\n⏱️  Testing actual FPS (5 seconds)...")
    
    frame_count = 0
    start_time = time.time()
    test_duration = 5.0
    
    brightness_sum = 0
    frame_times = []
    
    while time.time() - start_time < test_duration:
        frame_start = time.time()
        ret, frame = cap.read()
        
        if ret:
            frame_count += 1
            
            # Calculate brightness
            import numpy as np
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            brightness = np.mean(gray)
            brightness_sum += brightness
            
            # Calculate frame time
            frame_time = (time.time() - frame_start) * 1000
            frame_times.append(frame_time)
    
    elapsed = time.time() - start_time
    actual_fps_measured = frame_count / elapsed
    avg_brightness = brightness_sum / frame_count if frame_count > 0 else 0
    avg_frame_time = sum(frame_times) / len(frame_times) if frame_times else 0
    
    print(f"\n✅ Results:")
    print(f"   Frames captured: {frame_count}")
    print(f"   Duration: {elapsed:.2f} seconds")
    print(f"   Actual FPS: {actual_fps_measured:.1f} fps")
    print(f"   Avg frame time: {avg_frame_time:.1f} ms")
    print(f"   Avg brightness: {avg_brightness:.1f} (0-255)")
    
    # Evaluation
    print(f"\n📈 Evaluation:")
    
    if actual_fps_measured >= 25:
        print(f"   FPS: ✅ GOOD ({actual_fps_measured:.1f} fps)")
    elif actual_fps_measured >= 15:
        print(f"   FPS: ⚠️  OK ({actual_fps_measured:.1f} fps)")
    else:
        print(f"   FPS: ❌ LOW ({actual_fps_measured:.1f} fps)")
    
    if 80 <= avg_brightness <= 140:
        print(f"   Brightness: ✅ GOOD ({avg_brightness:.0f})")
    elif avg_brightness > 180:
        print(f"   Brightness: ⚠️  TOO BRIGHT ({avg_brightness:.0f})")
        print(f"      → Try: EXPOSURE = -9 or BRIGHTNESS = 80")
    elif avg_brightness < 60:
        print(f"   Brightness: ⚠️  TOO DARK ({avg_brightness:.0f})")
        print(f"      → Try: EXPOSURE = -5 or BRIGHTNESS = 120")
    else:
        print(f"   Brightness: ⚠️  OK ({avg_brightness:.0f})")
    
    # Recommendations
    print(f"\n💡 Recommendations:")
    
    if actual_fps_measured < 20:
        print("   📉 Low FPS detected:")
        print("      1. Reduce resolution to 640x480")
        print("      2. Disable preprocessing (USE_PREPROCESSING = False)")
        print("      3. Lower JPEG quality to 60")
        print("      4. Check CPU usage")
    
    if avg_brightness > 150:
        print("   ☀️  Image too bright:")
        print(f"      1. Set EXPOSURE = -9 (currently {actual_exposure})")
        print(f"      2. Set BRIGHTNESS = 80 (currently {actual_brightness})")
    
    cap.release()
    
    print("\n" + "=" * 70)
    print("✅ Test complete!")
    print("=" * 70)
    
    return True


if __name__ == "__main__":
    test_camera_fps()
