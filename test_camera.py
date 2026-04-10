#!/usr/bin/env python3
"""Quick test to find working camera"""
import cv2
import sys

def test_camera(camera_id):
    """Test a specific camera ID"""
    print(f"Testing camera {camera_id}...", end=" ", flush=True)
    try:
        cap = cv2.VideoCapture(camera_id, cv2.CAP_V4L2)
        if cap.isOpened():
            # Set timeout to avoid hanging
            cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 3000)
            ret, frame = cap.read()
            if ret and frame is not None:
                print(f"✅ WORKS! Frame size: {frame.shape}")
                cap.release()
                return True
            else:
                print("❌ Cannot read frame")
        else:
            print("❌ Cannot open")
        cap.release()
    except Exception as e:
        print(f"❌ Error: {e}")
    return False

print("🔍 Testing cameras in range 19-35...\n")
working_cameras = []

for i in range(19, 36):
    if test_camera(i):
        working_cameras.append(i)

print(f"\n{'='*50}")
if working_cameras:
    print(f"✅ Found {len(working_cameras)} working camera(s): {working_cameras}")
    print(f"   Use camera ID: {working_cameras[0]}")
else:
    print("❌ No working cameras found")
print('='*50)
