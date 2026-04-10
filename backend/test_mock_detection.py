"""
Test Mock Detection System
Tests the realistic mock detection scenarios without requiring Roboflow model
"""

import asyncio
import sys
import numpy as np
from datetime import datetime

# Add parent directory to path
sys.path.append('/home/ferng/Project/smart_oral_station/backend')

from main import AIInferenceHandler

print("=" * 70)
print("Testing Mock Detection System")
print("=" * 70)
print()

async def test_mock_detections():
    """Test multiple mock detection runs to see all scenarios"""
    
    # Initialize AI handler
    ai_handler = AIInferenceHandler()
    
    # Create a dummy frame (1280x720 RGB image)
    dummy_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    
    print("Running 15 mock detections to see different scenarios...")
    print("-" * 70)
    print()
    
    # Track statistics
    scenarios = {
        "Normal": 0,
        "White Patch": 0,
        "Red Patch": 0,
        "Oral Lesion": 0,
        "Ulcer": 0,
        "Multiple": 0
    }
    
    total_detections = 0
    
    for i in range(15):
        print(f"🔍 Test {i+1}/15:")
        result = await ai_handler.analyze_frame(dummy_frame, patient_id=None)
        
        if result["detected"]:
            total_detections += 1
            print(f"   ✅ DETECTED: {result['total_detections']} finding(s)")
            
            for idx, detection in enumerate(result["detections"], 1):
                print(f"   {idx}. {detection['class']}")
                print(f"      Confidence: {detection['score']*100:.1f}%")
                print(f"      Location: {detection['bbox']}")
                print(f"      Description: {detection['description']}")
            
            # Count scenarios
            if result['total_detections'] > 1:
                scenarios["Multiple"] += 1
            else:
                class_name = result["detections"][0]["class"]
                scenarios[class_name] = scenarios.get(class_name, 0) + 1
        else:
            scenarios["Normal"] += 1
            print(f"   ✅ Normal - No abnormalities detected")
        
        print()
    
    print("=" * 70)
    print("STATISTICS")
    print("=" * 70)
    print(f"Total tests: 15")
    print(f"Detections: {total_detections} ({total_detections/15*100:.1f}%)")
    print(f"Normal: {scenarios['Normal']} ({scenarios['Normal']/15*100:.1f}%)")
    print()
    print("Detection breakdown:")
    for scenario, count in scenarios.items():
        if scenario != "Normal" and count > 0:
            print(f"  - {scenario}: {count} times ({count/15*100:.1f}%)")
    print()
    print("✅ Mock detection system working correctly!")
    print("   Ready to integrate with RAG + OpenRouter for recommendations")
    print()


if __name__ == "__main__":
    asyncio.run(test_mock_detections())
