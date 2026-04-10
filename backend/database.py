"""
Database module for Smart Oral Station
Handles patient data storage and retrieval
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Any
import logging

logger = logging.getLogger(__name__)

class Database:
    """SQLite database manager for patient records and screening results"""
    
    def __init__(self, db_path: str = "smart_oral_station.db"):
        """Initialize database connection"""
        self.db_path = db_path
        self.conn = None
        self.init_database()
    
    def init_database(self):
        """Create database tables if they don't exist"""
        try:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row  # Enable column access by name
            
            cursor = self.conn.cursor()
            
            # Patients table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS patients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patient_id TEXT UNIQUE NOT NULL,
                    name TEXT,
                    age INTEGER,
                    gender TEXT,
                    country TEXT,
                    phone TEXT,
                    email TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Risk factors table (based on Kaggle dataset)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS risk_factors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patient_id TEXT NOT NULL,
                    tobacco_use TEXT,
                    alcohol_consumption TEXT,
                    hpv_infection TEXT,
                    betel_quid_use TEXT,
                    chronic_sun_exposure TEXT,
                    poor_oral_hygiene TEXT,
                    diet_fruits_vegetables TEXT,
                    family_history_cancer TEXT,
                    compromised_immune_system TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
                )
            """)
            
            # Screening results table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS screening_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference_id TEXT UNIQUE NOT NULL,
                    patient_id TEXT,
                    scan_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    duration_seconds INTEGER,
                    total_detections INTEGER DEFAULT 0,
                    high_priority_count INTEGER DEFAULT 0,
                    overall_status TEXT,
                    detections_json TEXT,
                    image_path TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
                )
            """)
            
            # Symptoms table (from Kaggle dataset features)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS symptoms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    screening_id INTEGER NOT NULL,
                    oral_lesions TEXT,
                    unexplained_bleeding TEXT,
                    difficulty_swallowing TEXT,
                    white_red_patches TEXT,
                    tumor_size_cm REAL,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (screening_id) REFERENCES screening_results(id)
                )
            """)
            
            # AI predictions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ai_predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    screening_id INTEGER NOT NULL,
                    model_version TEXT,
                    prediction_class TEXT,
                    confidence_score REAL,
                    risk_score REAL,
                    recommendations_json TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (screening_id) REFERENCES screening_results(id)
                )
            """)
            
            # Dataset records table (to store Kaggle dataset for training)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dataset_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    dataset_id INTEGER,
                    country TEXT,
                    age INTEGER,
                    gender TEXT,
                    tobacco_use TEXT,
                    alcohol_consumption TEXT,
                    hpv_infection TEXT,
                    betel_quid_use TEXT,
                    chronic_sun_exposure TEXT,
                    poor_oral_hygiene TEXT,
                    diet TEXT,
                    family_history TEXT,
                    immune_system TEXT,
                    oral_lesions TEXT,
                    unexplained_bleeding TEXT,
                    difficulty_swallowing TEXT,
                    white_red_patches TEXT,
                    tumor_size REAL,
                    cancer_stage INTEGER,
                    treatment_type TEXT,
                    survival_rate REAL,
                    cost_of_treatment REAL,
                    economic_burden INTEGER,
                    early_diagnosis TEXT,
                    oral_cancer_diagnosis TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            self.conn.commit()
            logger.info(f"✅ Database initialized: {self.db_path}")
            
        except Exception as e:
            logger.error(f"❌ Database initialization error: {e}")
            raise
    
    # ==================== Patient Management ====================
    
    def create_patient(self, patient_data: Dict[str, Any]) -> Optional[str]:
        """Create a new patient record"""
        try:
            cursor = self.conn.cursor()
            
            # Generate patient ID if not provided
            if 'patient_id' not in patient_data:
                patient_data['patient_id'] = f"PT-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            cursor.execute("""
                INSERT INTO patients (patient_id, name, age, gender, country, phone, email)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                patient_data.get('patient_id'),
                patient_data.get('name'),
                patient_data.get('age'),
                patient_data.get('gender'),
                patient_data.get('country'),
                patient_data.get('phone'),
                patient_data.get('email')
            ))
            
            self.conn.commit()
            logger.info(f"✅ Patient created: {patient_data['patient_id']}")
            return patient_data['patient_id']
            
        except sqlite3.IntegrityError:
            logger.warning(f"Patient already exists: {patient_data.get('patient_id')}")
            return patient_data.get('patient_id')
        except Exception as e:
            logger.error(f"❌ Error creating patient: {e}")
            return None
    
    def get_patient(self, patient_id: str) -> Optional[Dict[str, Any]]:
        """Get patient by ID"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM patients WHERE patient_id = ?", (patient_id,))
            row = cursor.fetchone()
            
            if row:
                return dict(row)
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting patient: {e}")
            return None
    
    def update_patient(self, patient_id: str, patient_data: Dict[str, Any]) -> bool:
        """Update patient information"""
        try:
            cursor = self.conn.cursor()
            
            set_clauses = []
            values = []
            
            for key, value in patient_data.items():
                if key != 'patient_id':
                    set_clauses.append(f"{key} = ?")
                    values.append(value)
            
            if not set_clauses:
                return False
            
            set_clauses.append("updated_at = CURRENT_TIMESTAMP")
            values.append(patient_id)
            
            query = f"UPDATE patients SET {', '.join(set_clauses)} WHERE patient_id = ?"
            cursor.execute(query, values)
            self.conn.commit()
            
            logger.info(f"✅ Patient updated: {patient_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error updating patient: {e}")
            return False
    
    # ==================== Risk Factors Management ====================
    
    def save_risk_factors(self, patient_id: str, risk_data: Dict[str, Any]) -> bool:
        """Save patient risk factors"""
        try:
            cursor = self.conn.cursor()
            
            cursor.execute("""
                INSERT INTO risk_factors (
                    patient_id, tobacco_use, alcohol_consumption, hpv_infection,
                    betel_quid_use, chronic_sun_exposure, poor_oral_hygiene,
                    diet_fruits_vegetables, family_history_cancer, compromised_immune_system
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                patient_id,
                risk_data.get('tobacco_use'),
                risk_data.get('alcohol_consumption'),
                risk_data.get('hpv_infection'),
                risk_data.get('betel_quid_use'),
                risk_data.get('chronic_sun_exposure'),
                risk_data.get('poor_oral_hygiene'),
                risk_data.get('diet_fruits_vegetables'),
                risk_data.get('family_history_cancer'),
                risk_data.get('compromised_immune_system')
            ))
            
            self.conn.commit()
            logger.info(f"✅ Risk factors saved for patient: {patient_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error saving risk factors: {e}")
            return False
    
    def get_risk_factors(self, patient_id: str) -> Optional[Dict[str, Any]]:
        """Get patient risk factors"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT * FROM risk_factors 
                WHERE patient_id = ? 
                ORDER BY created_at DESC 
                LIMIT 1
            """, (patient_id,))
            
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting risk factors: {e}")
            return None
    
    # ==================== Screening Results Management ====================
    
    def save_screening_result(self, result_data: Dict[str, Any]) -> Optional[int]:
        """Save screening result"""
        try:
            cursor = self.conn.cursor()
            
            detections_json = json.dumps(result_data.get('detections', []))
            
            cursor.execute("""
                INSERT INTO screening_results (
                    reference_id, patient_id, duration_seconds, total_detections,
                    high_priority_count, overall_status, detections_json, image_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                result_data.get('reference_id'),
                result_data.get('patient_id'),
                result_data.get('duration_seconds'),
                result_data.get('total_detections', 0),
                result_data.get('high_priority_count', 0),
                result_data.get('overall_status'),
                detections_json,
                result_data.get('image_path')
            ))
            
            screening_id = cursor.lastrowid
            self.conn.commit()
            
            logger.info(f"✅ Screening result saved: {result_data.get('reference_id')}")
            return screening_id
            
        except Exception as e:
            logger.error(f"❌ Error saving screening result: {e}")
            return None
    
    def get_screening_result(self, reference_id: str) -> Optional[Dict[str, Any]]:
        """Get screening result by reference ID"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT * FROM screening_results WHERE reference_id = ?
            """, (reference_id,))
            
            row = cursor.fetchone()
            if row:
                result = dict(row)
                # Parse JSON detections
                if result.get('detections_json'):
                    result['detections'] = json.loads(result['detections_json'])
                return result
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting screening result: {e}")
            return None
    
    def get_patient_screenings(self, patient_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get all screenings for a patient"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT * FROM screening_results 
                WHERE patient_id = ? 
                ORDER BY scan_date DESC 
                LIMIT ?
            """, (patient_id, limit))
            
            results = []
            for row in cursor.fetchall():
                result = dict(row)
                if result.get('detections_json'):
                    result['detections'] = json.loads(result['detections_json'])
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Error getting patient screenings: {e}")
            return []
    
    # ==================== Dataset Management ====================
    
    def import_kaggle_dataset(self, csv_path: str, batch_size: int = 1000) -> int:
        """Import Kaggle dataset into database"""
        try:
            import pandas as pd
            
            logger.info(f"📥 Importing dataset from: {csv_path}")
            df = pd.read_csv(csv_path)
            
            cursor = self.conn.cursor()
            imported_count = 0
            
            for i in range(0, len(df), batch_size):
                batch = df.iloc[i:i+batch_size]
                
                for _, row in batch.iterrows():
                    cursor.execute("""
                        INSERT INTO dataset_records (
                            dataset_id, country, age, gender, tobacco_use, alcohol_consumption,
                            hpv_infection, betel_quid_use, chronic_sun_exposure, poor_oral_hygiene,
                            diet, family_history, immune_system, oral_lesions, unexplained_bleeding,
                            difficulty_swallowing, white_red_patches, tumor_size, cancer_stage,
                            treatment_type, survival_rate, cost_of_treatment, economic_burden,
                            early_diagnosis, oral_cancer_diagnosis
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        int(row['ID']),
                        row['Country'],
                        int(row['Age']),
                        row['Gender'],
                        row['Tobacco Use'],
                        row['Alcohol Consumption'],
                        row['HPV Infection'],
                        row['Betel Quid Use'],
                        row['Chronic Sun Exposure'],
                        row['Poor Oral Hygiene'],
                        row['Diet (Fruits & Vegetables Intake)'],
                        row['Family History of Cancer'],
                        row['Compromised Immune System'],
                        row['Oral Lesions'],
                        row['Unexplained Bleeding'],
                        row['Difficulty Swallowing'],
                        row['White or Red Patches in Mouth'],
                        float(row['Tumor Size (cm)']),
                        int(row['Cancer Stage']),
                        row['Treatment Type'],
                        float(row['Survival Rate (5-Year, %)']),
                        float(row['Cost of Treatment (USD)']),
                        int(row['Economic Burden (Lost Workdays per Year)']),
                        row['Early Diagnosis'],
                        row['Oral Cancer (Diagnosis)']
                    ))
                
                self.conn.commit()
                imported_count += len(batch)
                logger.info(f"   Imported {imported_count}/{len(df)} records...")
            
            logger.info(f"✅ Dataset import complete: {imported_count} records")
            return imported_count
            
        except Exception as e:
            logger.error(f"❌ Error importing dataset: {e}")
            return 0
    
    def get_dataset_stats(self) -> Dict[str, Any]:
        """Get statistics from the dataset"""
        try:
            cursor = self.conn.cursor()
            
            stats = {}
            
            # Total records
            cursor.execute("SELECT COUNT(*) FROM dataset_records")
            stats['total_records'] = cursor.fetchone()[0]
            
            # Cancer cases
            cursor.execute("""
                SELECT COUNT(*) FROM dataset_records 
                WHERE oral_cancer_diagnosis = 'Yes'
            """)
            stats['cancer_cases'] = cursor.fetchone()[0]
            
            # Age distribution
            cursor.execute("""
                SELECT 
                    AVG(age) as avg_age,
                    MIN(age) as min_age,
                    MAX(age) as max_age
                FROM dataset_records
            """)
            age_stats = cursor.fetchone()
            stats['age'] = {
                'avg': age_stats[0],
                'min': age_stats[1],
                'max': age_stats[2]
            }
            
            # Gender distribution
            cursor.execute("""
                SELECT gender, COUNT(*) as count
                FROM dataset_records
                GROUP BY gender
            """)
            stats['gender'] = {row[0]: row[1] for row in cursor.fetchall()}
            
            return stats
            
        except Exception as e:
            logger.error(f"❌ Error getting dataset stats: {e}")
            return {}
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")
    
    def __del__(self):
        """Destructor to ensure connection is closed"""
        self.close()


# Singleton instance
_db_instance = None

def get_database() -> Database:
    """Get or create database singleton instance"""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance
