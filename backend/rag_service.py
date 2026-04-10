"""
RAG (Retrieval-Augmented Generation) Service
Retrieves relevant context from database and images for AI recommendations
"""

import logging
from typing import Dict, List, Optional, Any
import numpy as np
from database import get_database

logger = logging.getLogger(__name__)

class RAGService:
    """Service for retrieving context from database for RAG"""
    
    def __init__(self):
        """Initialize RAG service"""
        self.db = get_database()
        logger.info("📚 RAG service initialized")
    
    def get_patient_context(self, patient_id: Optional[str]) -> Optional[Dict[str, Any]]:
        """
        Retrieve patient information and history
        
        Args:
            patient_id: Patient ID
            
        Returns:
            Patient context dict or None
        """
        if not patient_id:
            return None
        
        try:
            # Get patient data
            patient = self.db.get_patient(patient_id)
            if not patient:
                return None
            
            # Get risk factors
            risk_factors = self.db.get_risk_factors(patient_id)
            
            # Get screening history
            screening_history = self.db.get_patient_screenings(patient_id, limit=5)
            
            context = {
                "patient": patient,
                "risk_factors": risk_factors,
                "screening_history": screening_history,
                "total_screenings": len(screening_history)
            }
            
            logger.info(f"✅ Retrieved context for patient: {patient_id}")
            return context
            
        except Exception as e:
            logger.error(f"❌ Error retrieving patient context: {e}")
            return None
    
    def get_dataset_context(self, patient_age: Optional[int] = None, 
                          patient_gender: Optional[str] = None) -> str:
        """
        Get relevant statistical context from dataset
        
        Args:
            patient_age: Patient age for similar cohort analysis
            patient_gender: Patient gender for statistics
            
        Returns:
            Formatted context string
        """
        try:
            stats = self.db.get_dataset_stats()
            
            context_parts = []
            context_parts.append("Based on our dataset of 84,922 oral health cases:")
            
            # Overall statistics
            total = stats.get("total_records", 0)
            cancer = stats.get("cancer_cases", 0)
            if total > 0:
                cancer_rate = (cancer / total) * 100
                context_parts.append(f"- Overall cancer prevalence: {cancer_rate:.1f}%")
            
            # Age statistics
            age_stats = stats.get("age", {})
            if age_stats:
                avg_age = age_stats.get('avg', 0) or 0
                min_age = age_stats.get('min', 0) or 0
                max_age = age_stats.get('max', 0) or 0
                context_parts.append(f"- Average age in dataset: {avg_age:.1f} years")
                context_parts.append(f"- Age range: {min_age}-{max_age} years")
            
            # Gender distribution
            gender_stats = stats.get("gender", {})
            if gender_stats:
                male_count = gender_stats.get("Male", 0)
                female_count = gender_stats.get("Female", 0)
                total_gender = male_count + female_count
                if total_gender > 0:
                    male_pct = (male_count / total_gender) * 100
                    context_parts.append(f"- Gender distribution: Male {male_pct:.1f}%, Female {100-male_pct:.1f}%")
            
            # Patient-specific context
            if patient_age:
                age_group = self._get_age_group(patient_age)
                context_parts.append(f"- Patient age group: {age_group}")
            
            if patient_gender:
                context_parts.append(f"- Patient gender: {patient_gender}")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"❌ Error getting dataset context: {e}")
            return "Dataset statistics unavailable"
    
    def get_similar_cases(self, detection_results: Dict[str, Any],
                         patient_age: Optional[int] = None,
                         limit: int = 5) -> List[Dict[str, Any]]:
        """
        Find similar cases from dataset based on detection results and demographics
        
        Args:
            detection_results: Current detection results
            patient_age: Patient age
            limit: Maximum number of similar cases
            
        Returns:
            List of similar cases
        """
        try:
            # This is a simplified version - in production, you'd use
            # vector similarity search or more sophisticated matching
            
            cursor = self.db.conn.cursor()
            
            # Build query based on available information
            query = "SELECT * FROM dataset_records WHERE 1=1"
            params = []
            
            # Age-based filtering
            if patient_age:
                age_range = 10  # +/- 10 years
                query += " AND age BETWEEN ? AND ?"
                params.extend([patient_age - age_range, patient_age + age_range])
            
            # Filter by cancer diagnosis if detections found
            detections = detection_results.get("detections", [])
            if detections:
                query += " AND oral_cancer_diagnosis = 'Yes'"
            
            query += " ORDER BY RANDOM() LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            
            similar_cases = []
            for row in cursor.fetchall():
                similar_cases.append(dict(row))
            
            logger.info(f"✅ Found {len(similar_cases)} similar cases")
            return similar_cases
            
        except Exception as e:
            logger.error(f"❌ Error finding similar cases: {e}")
            return []
    
    def get_risk_assessment_context(self, risk_factors: Optional[Dict[str, Any]]) -> str:
        """
        Generate risk assessment context based on risk factors and dataset
        
        Args:
            risk_factors: Patient risk factors
            
        Returns:
            Formatted risk assessment context
        """
        if not risk_factors:
            return "No risk factors data available"
        
        try:
            risk_context = []
            risk_context.append("Risk Factor Analysis:")
            
            # Count positive risk factors
            high_risk_factors = []
            moderate_risk_factors = []
            
            if risk_factors.get("tobacco_use") == "Yes":
                high_risk_factors.append("Tobacco use (significantly increases cancer risk)")
            
            if risk_factors.get("alcohol_consumption") == "Heavy":
                high_risk_factors.append("Heavy alcohol consumption")
            elif risk_factors.get("alcohol_consumption") == "Moderate":
                moderate_risk_factors.append("Moderate alcohol consumption")
            
            if risk_factors.get("hpv_infection") == "Yes":
                high_risk_factors.append("HPV infection (linked to oral cancers)")
            
            if risk_factors.get("betel_quid_use") == "Yes":
                high_risk_factors.append("Betel quid use (major risk factor in Asia)")
            
            if risk_factors.get("poor_oral_hygiene") == "Yes":
                moderate_risk_factors.append("Poor oral hygiene")
            
            if risk_factors.get("family_history_cancer") == "Yes":
                moderate_risk_factors.append("Family history of cancer")
            
            if risk_factors.get("compromised_immune_system") == "Yes":
                high_risk_factors.append("Compromised immune system")
            
            # Build context
            if high_risk_factors:
                risk_context.append(f"- High-risk factors present ({len(high_risk_factors)}):")
                for factor in high_risk_factors:
                    risk_context.append(f"  • {factor}")
            
            if moderate_risk_factors:
                risk_context.append(f"- Moderate-risk factors present ({len(moderate_risk_factors)}):")
                for factor in moderate_risk_factors:
                    risk_context.append(f"  • {factor}")
            
            if not high_risk_factors and not moderate_risk_factors:
                risk_context.append("- No significant risk factors identified")
                risk_context.append("- Continue preventive care and regular screenings")
            
            # Overall risk assessment
            total_risk_score = len(high_risk_factors) * 2 + len(moderate_risk_factors)
            if total_risk_score >= 4:
                risk_level = "High"
            elif total_risk_score >= 2:
                risk_level = "Moderate"
            else:
                risk_level = "Low"
            
            risk_context.append(f"- Overall risk level: {risk_level}")
            
            return "\n".join(risk_context)
            
        except Exception as e:
            logger.error(f"❌ Error generating risk assessment: {e}")
            return "Risk assessment unavailable"
    
    def get_image_context(self, image_data: Optional[bytes], 
                         detection_results: Dict[str, Any]) -> str:
        """
        Generate context from image and detection results
        
        Args:
            image_data: Raw image bytes
            detection_results: Detection results with bounding boxes
            
        Returns:
            Formatted image context
        """
        try:
            detections = detection_results.get("detections", [])
            
            if not detections:
                return "Image analysis: No abnormalities detected in oral cavity"
            
            context_parts = []
            context_parts.append(f"Image analysis: {len(detections)} abnormality(ies) detected")
            
            # Analyze detection patterns
            high_conf = [d for d in detections if d.get("score", 0) > 0.7]
            medium_conf = [d for d in detections if 0.5 <= d.get("score", 0) <= 0.7]
            
            if high_conf:
                context_parts.append(f"- High confidence detections: {len(high_conf)}")
                for i, det in enumerate(high_conf, 1):
                    bbox = det.get("bbox", [0, 0, 0, 0])
                    context_parts.append(f"  {i}. {det.get('class', 'Unknown')} "
                                       f"(confidence: {det.get('score', 0):.1%}) "
                                       f"at position ({bbox[0]}, {bbox[1]})")
            
            if medium_conf:
                context_parts.append(f"- Medium confidence detections: {len(medium_conf)}")
            
            # Location analysis
            if detections:
                avg_x = np.mean([d.get("bbox", [0])[0] for d in detections])
                avg_y = np.mean([d.get("bbox", [0, 0])[1] for d in detections])
                context_parts.append(f"- Average detection location: ({avg_x:.0f}, {avg_y:.0f})")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"❌ Error generating image context: {e}")
            return "Image context unavailable"
    
    def _get_age_group(self, age: int) -> str:
        """Categorize age into groups"""
        if age < 30:
            return "Young adult (<30)"
        elif age < 45:
            return "Middle-aged (30-44)"
        elif age < 60:
            return "Mature adult (45-59)"
        elif age < 75:
            return "Senior (60-74)"
        else:
            return "Elderly (75+)"
    
    def build_comprehensive_context(self,
                                   detection_results: Dict[str, Any],
                                   patient_id: Optional[str] = None,
                                   image_data: Optional[bytes] = None) -> Dict[str, Any]:
        """
        Build comprehensive context for RAG from all available sources
        
        Args:
            detection_results: AI detection results
            patient_id: Patient ID for history lookup
            image_data: Raw image data
            
        Returns:
            Dict containing all context information
        """
        logger.info("📊 Building comprehensive RAG context...")
        
        context = {
            "detection_results": detection_results,
            "patient_data": None,
            "risk_factors": None,
            "dataset_context": None,
            "image_context": None,
            "similar_cases": []
        }
        
        # Get patient context
        if patient_id:
            patient_context = self.get_patient_context(patient_id)
            if patient_context:
                context["patient_data"] = patient_context.get("patient")
                context["risk_factors"] = patient_context.get("risk_factors")
        
        # Get dataset context
        patient_age = context["patient_data"].get("age") if context["patient_data"] else None
        patient_gender = context["patient_data"].get("gender") if context["patient_data"] else None
        context["dataset_context"] = self.get_dataset_context(patient_age, patient_gender)
        
        # Get image context
        if image_data:
            context["image_context"] = self.get_image_context(image_data, detection_results)
        
        # Get similar cases
        context["similar_cases"] = self.get_similar_cases(detection_results, patient_age, limit=3)
        
        logger.info("✅ Comprehensive RAG context built successfully")
        return context


# Singleton instance
_rag_instance = None

def get_rag_service() -> RAGService:
    """Get or create RAG service singleton"""
    global _rag_instance
    
    if _rag_instance is None:
        _rag_instance = RAGService()
    
    return _rag_instance
