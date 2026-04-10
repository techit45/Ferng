#!/usr/bin/env python3
"""
Test RAG and OpenRouter integration
"""

import sys
import os
import asyncio
sys.path.insert(0, os.path.dirname(__file__))

from openrouter_service import get_openrouter_service
from rag_service import get_rag_service
from database import get_database
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def test_rag_recommendations():
    """Test RAG-enhanced AI recommendations"""
    
    print("=" * 70)
    print("Testing RAG + OpenRouter Integration")
    print("=" * 70)
    
    # 1. Test OpenRouter connection
    print("\n1️⃣ Testing OpenRouter API connection...")
    openrouter = get_openrouter_service()
    if openrouter.test_connection():
        print("   ✅ OpenRouter API connected successfully")
    else:
        print("   ❌ OpenRouter API connection failed")
        return
    
    # 2. Initialize services
    print("\n2️⃣ Initializing RAG service...")
    rag = get_rag_service()
    db = get_database()  # Use singleton
    print("   ✅ RAG service initialized")
    
    # 3. Create test patient with risk factors
    print("\n3️⃣ Creating test patient with risk factors...")
    patient_data = {
        "name": "Test Patient",
        "age": 55,
        "gender": "Male",
        "country": "Thailand",
        "phone": "0812345678"
    }
    patient_id = db.create_patient(patient_data)
    print(f"   ✅ Patient created: {patient_id}")
    
    # Add risk factors
    risk_data = {
        "tobacco_use": "Yes",
        "alcohol_consumption": "Heavy",
        "hpv_infection": "No",
        "betel_quid_use": "Yes",
        "chronic_sun_exposure": "Moderate",
        "poor_oral_hygiene": "Yes",
        "diet_fruits_vegetables": "Poor",
        "family_history_cancer": "Yes",
        "compromised_immune_system": "No"
    }
    db.save_risk_factors(patient_id, risk_data)
    print("   ✅ Risk factors saved")
    
    # 4. Simulate detection results
    print("\n4️⃣ Simulating AI detection results...")
    detection_results = {
        "detected": True,
        "detections": [
            {
                "class": "White Patch",
                "score": 0.87,
                "bbox": [450, 320, 120, 85]
            },
            {
                "class": "Oral Lesion",
                "score": 0.92,
                "bbox": [280, 190, 95, 75]
            }
        ],
        "total_detections": 2,
        "timestamp": "2026-01-15T12:00:00"
    }
    print(f"   ✅ Detected {len(detection_results['detections'])} abnormalities")
    
    # 5. Build RAG context
    print("\n5️⃣ Building comprehensive RAG context...")
    rag_context = rag.build_comprehensive_context(
        detection_results=detection_results,
        patient_id=patient_id,
        image_data=None
    )
    
    print("   Context built:")
    print(f"   - Patient data: {rag_context['patient_data'] is not None}")
    print(f"   - Risk factors: {rag_context['risk_factors'] is not None}")
    print(f"   - Dataset context available: {rag_context['dataset_context'] is not None}")
    print(f"   - Similar cases found: {len(rag_context['similar_cases'])}")
    
    # 6. Generate AI recommendations
    print("\n6️⃣ Generating AI recommendations with OpenRouter...")
    print("   ⏳ This may take a few seconds...")
    
    recommendations = openrouter.generate_recommendations(
        detection_results=detection_results,
        patient_data=rag_context.get("patient_data"),
        risk_factors=rag_context.get("risk_factors"),
        dataset_context=rag_context.get("dataset_context")
    )
    
    if recommendations.get("success"):
        print("\n   ✅ Recommendations generated successfully!")
        print(f"   Model used: {recommendations.get('model_used')}")
        print(f"\n   {'-' * 66}")
        print("   RECOMMENDATIONS:")
        print(f"   {'-' * 66}")
        print(recommendations.get("recommendations"))
        print(f"   {'-' * 66}")
        
        # Token usage
        usage = recommendations.get("usage", {})
        if usage:
            print(f"\n   Token usage:")
            print(f"   - Prompt: {usage.get('prompt_tokens', 0)}")
            print(f"   - Completion: {usage.get('completion_tokens', 0)}")
            print(f"   - Total: {usage.get('total_tokens', 0)}")
    else:
        print(f"   ❌ Failed to generate recommendations: {recommendations.get('error')}")
        print(f"   Fallback recommendations:")
        print(recommendations.get("recommendations"))
    
    print("\n" + "=" * 70)
    print("Test Complete!")
    print("=" * 70)
    
    # Cleanup
    db.close()

if __name__ == "__main__":
    asyncio.run(test_rag_recommendations())
