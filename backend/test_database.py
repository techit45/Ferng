#!/usr/bin/env python3
"""
Test database functionality and import Kaggle dataset
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from database import Database
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

print("=" * 60)
print("Testing Database Module")
print("=" * 60)

# Initialize database
db = Database("test_smart_oral_station.db")

print("\n1️⃣ Testing Patient Creation...")
patient_data = {
    "name": "John Doe",
    "age": 45,
    "gender": "Male",
    "country": "Thailand",
    "phone": "0812345678",
    "email": "john@example.com"
}

patient_id = db.create_patient(patient_data)
print(f"   ✅ Patient created: {patient_id}")

print("\n2️⃣ Testing Patient Retrieval...")
patient = db.get_patient(patient_id)
print(f"   ✅ Retrieved patient: {patient['name']}, Age: {patient['age']}")

print("\n3️⃣ Testing Risk Factors...")
risk_data = {
    "tobacco_use": "Yes",
    "alcohol_consumption": "Moderate",
    "hpv_infection": "No",
    "betel_quid_use": "No",
    "chronic_sun_exposure": "Low",
    "poor_oral_hygiene": "No",
    "diet_fruits_vegetables": "Good",
    "family_history_cancer": "No",
    "compromised_immune_system": "No"
}

db.save_risk_factors(patient_id, risk_data)
print("   ✅ Risk factors saved")

retrieved_risk = db.get_risk_factors(patient_id)
print(f"   ✅ Retrieved risk factors: Tobacco={retrieved_risk['tobacco_use']}")

print("\n4️⃣ Testing Screening Result...")
screening_data = {
    "reference_id": "SOS-1234567890-1234",
    "patient_id": patient_id,
    "duration_seconds": 120,
    "total_detections": 2,
    "high_priority_count": 1,
    "overall_status": "Requires Attention",
    "detections": [
        {"class": "Lesion", "score": 0.85, "bbox": [100, 150, 50, 50]},
        {"class": "Red Patch", "score": 0.72, "bbox": [200, 250, 40, 40]}
    ],
    "image_path": "/path/to/image.jpg"
}

screening_id = db.save_screening_result(screening_data)
print(f"   ✅ Screening result saved: ID={screening_id}")

retrieved_screening = db.get_screening_result("SOS-1234567890-1234")
print(f"   ✅ Retrieved screening: {retrieved_screening['total_detections']} detections")

print("\n5️⃣ Importing Kaggle Dataset...")
dataset_path = "/home/ferng/.cache/kagglehub/datasets/ankushpanday2/oral-cancer-prediction-dataset/versions/1/oral_cancer_prediction_dataset.csv"

if os.path.exists(dataset_path):
    print(f"   📂 Dataset found: {dataset_path}")
    print("   ⏳ Importing... (this may take a while)")
    count = db.import_kaggle_dataset(dataset_path, batch_size=500)
    print(f"   ✅ Imported {count} records from Kaggle dataset")
    
    print("\n6️⃣ Dataset Statistics...")
    stats = db.get_dataset_stats()
    print(f"   Total records: {stats.get('total_records', 0)}")
    print(f"   Cancer cases: {stats.get('cancer_cases', 0)}")
    print(f"   Average age: {stats.get('age', {}).get('avg', 0):.1f}")
    print(f"   Age range: {stats.get('age', {}).get('min', 0)}-{stats.get('age', {}).get('max', 0)}")
    print(f"   Gender distribution: {stats.get('gender', {})}")
else:
    print(f"   ❌ Dataset not found at: {dataset_path}")
    print("   Run test_dataset.py first to download the dataset")

print("\n" + "=" * 60)
print("Database Test Complete!")
print("=" * 60)

db.close()
