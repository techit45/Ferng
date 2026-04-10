"""
OpenRouter API Service for Smart Oral Station
Provides AI-powered recommendations using OpenRouter API
"""

import requests
import json
import logging
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

class OpenRouterService:
    """Service for interacting with OpenRouter API"""
    
    def __init__(self, api_key: str):
        """
        Initialize OpenRouter service
        
        Args:
            api_key: OpenRouter API key
        """
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "https://smart-oral-station.local",
            "X-Title": "Smart Oral Station",
            "Content-Type": "application/json"
        }
        self.default_model = "openai/gpt-4o-mini"  # Fast and cost-effective
        logger.info("🤖 OpenRouter service initialized")
    
    def generate_recommendations(
        self,
        detection_results: Dict[str, Any],
        patient_data: Optional[Dict[str, Any]] = None,
        risk_factors: Optional[Dict[str, Any]] = None,
        dataset_context: Optional[str] = None,
        model: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate detailed recommendations based on detection results and patient data
        
        Args:
            detection_results: Detection results from AI model
            patient_data: Patient demographic and clinical data
            risk_factors: Patient risk factors
            dataset_context: Statistical context from dataset
            model: OpenRouter model to use (default: gpt-4o-mini)
            
        Returns:
            Dict with recommendations and analysis
        """
        try:
            # Build comprehensive prompt
            prompt = self._build_prompt(
                detection_results,
                patient_data,
                risk_factors,
                dataset_context
            )
            
            # Call OpenRouter API
            response = requests.post(
                url=self.base_url,
                headers=self.headers,
                json={
                    "model": model or self.default_model,
                    "messages": [
                        {
                            "role": "system",
                            "content": self._get_system_prompt()
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "temperature": 0.7,
                    "max_tokens": 2000
                },
                timeout=30
            )
            
            response.raise_for_status()
            result = response.json()
            
            # Extract recommendations
            if "choices" in result and len(result["choices"]) > 0:
                content = result["choices"][0]["message"]["content"]
                
                return {
                    "success": True,
                    "recommendations": content,
                    "model_used": result.get("model", model or self.default_model),
                    "usage": result.get("usage", {}),
                    "raw_response": result
                }
            else:
                logger.error("❌ No choices in OpenRouter response")
                return {
                    "success": False,
                    "error": "No recommendations generated",
                    "raw_response": result
                }
                
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ OpenRouter API error: {e}")
            return {
                "success": False,
                "error": str(e),
                "recommendations": self._get_fallback_recommendations(detection_results)
            }
        except Exception as e:
            logger.error(f"❌ Error generating recommendations: {e}")
            return {
                "success": False,
                "error": str(e),
                "recommendations": self._get_fallback_recommendations(detection_results)
            }
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for AI"""
        return """You are an expert oral health specialist AI assistant for the Smart Oral Station system. 
Your role is to analyze oral cavity screening results and provide detailed, actionable recommendations.

Your responsibilities:
1. Analyze detection results from computer vision models
2. Consider patient demographics and risk factors
3. Provide evidence-based recommendations
4. Explain findings in clear, accessible language
5. Recommend appropriate follow-up actions
6. Estimate risk levels based on multiple factors

Guidelines:
- Be precise and professional
- Use medical terminology when appropriate, but explain it
- Prioritize patient safety
- Recommend dental/medical consultation for concerning findings
- Consider cultural and regional health contexts
- Provide both immediate and long-term recommendations

Output format:
Provide recommendations in a structured format with:
1. Summary Assessment
2. Detailed Findings Analysis
3. Risk Assessment
4. Immediate Actions
5. Follow-up Recommendations
6. Preventive Care Advice
7. Additional Notes (if applicable)
"""
    
    def _build_prompt(
        self,
        detection_results: Dict[str, Any],
        patient_data: Optional[Dict[str, Any]],
        risk_factors: Optional[Dict[str, Any]],
        dataset_context: Optional[str]
    ) -> str:
        """Build comprehensive prompt from all available data"""
        
        prompt_parts = []
        
        # Header
        prompt_parts.append("# Oral Health Screening Analysis Request")
        prompt_parts.append("")
        
        # Detection Results
        prompt_parts.append("## Detection Results")
        detections = detection_results.get("detections", [])
        if detections:
            prompt_parts.append(f"Total detections: {len(detections)}")
            for i, det in enumerate(detections, 1):
                prompt_parts.append(f"\nDetection #{i}:")
                prompt_parts.append(f"- Class: {det.get('class', 'Unknown')}")
                prompt_parts.append(f"- Confidence: {det.get('score', 0):.2%}")
                prompt_parts.append(f"- Location: {det.get('bbox', [])}")
        else:
            prompt_parts.append("No abnormalities detected")
        
        prompt_parts.append("")
        
        # Patient Data
        if patient_data:
            prompt_parts.append("## Patient Information")
            if patient_data.get("age"):
                prompt_parts.append(f"- Age: {patient_data['age']} years")
            if patient_data.get("gender"):
                prompt_parts.append(f"- Gender: {patient_data['gender']}")
            if patient_data.get("country"):
                prompt_parts.append(f"- Country: {patient_data['country']}")
            prompt_parts.append("")
        
        # Risk Factors
        if risk_factors:
            prompt_parts.append("## Risk Factors")
            risk_items = []
            
            if risk_factors.get("tobacco_use") == "Yes":
                risk_items.append("Tobacco use")
            if risk_factors.get("alcohol_consumption") in ["Heavy", "Moderate"]:
                risk_items.append(f"Alcohol consumption: {risk_factors['alcohol_consumption']}")
            if risk_factors.get("hpv_infection") == "Yes":
                risk_items.append("HPV infection")
            if risk_factors.get("betel_quid_use") == "Yes":
                risk_items.append("Betel quid use")
            if risk_factors.get("poor_oral_hygiene") == "Yes":
                risk_items.append("Poor oral hygiene")
            if risk_factors.get("family_history_cancer") == "Yes":
                risk_items.append("Family history of cancer")
            
            if risk_items:
                for item in risk_items:
                    prompt_parts.append(f"- {item}")
            else:
                prompt_parts.append("- No significant risk factors reported")
            
            prompt_parts.append("")
        
        # Dataset Context
        if dataset_context:
            prompt_parts.append("## Statistical Context")
            prompt_parts.append(dataset_context)
            prompt_parts.append("")
        
        # Request
        prompt_parts.append("## Request")
        prompt_parts.append("Please provide a comprehensive analysis with:")
        prompt_parts.append("1. Overall assessment of oral health status")
        prompt_parts.append("2. Detailed explanation of each detection (if any)")
        prompt_parts.append("3. Risk level estimation (Low/Moderate/High)")
        prompt_parts.append("4. Immediate actions needed")
        prompt_parts.append("5. Follow-up recommendations (timeline)")
        prompt_parts.append("6. Preventive care advice")
        prompt_parts.append("7. Lifestyle modifications (if applicable)")
        prompt_parts.append("")
        prompt_parts.append("Format the response in clear sections with markdown formatting.")
        
        return "\n".join(prompt_parts)
    
    def _get_fallback_recommendations(self, detection_results: Dict[str, Any]) -> str:
        """Generate basic fallback recommendations if API fails"""
        detections = detection_results.get("detections", [])
        
        if not detections:
            return """# Screening Results: No Abnormalities Detected

## Summary Assessment
The oral cavity screening shows no detectable abnormalities. This is a positive result.

## Recommendations
1. Continue maintaining good oral hygiene practices
2. Schedule regular dental check-ups every 6 months
3. Maintain a balanced diet rich in fruits and vegetables
4. Avoid tobacco and limit alcohol consumption
5. Monitor for any changes in oral health

## Follow-up
- Next routine screening: 6 months
- Contact dentist if you notice any changes
"""
        
        high_priority = sum(1 for d in detections if d.get("score", 0) > 0.7)
        
        if high_priority > 0:
            return f"""# Screening Results: {len(detections)} Abnormalities Detected

## Summary Assessment
The screening detected {len(detections)} abnormality(ies), with {high_priority} requiring immediate attention.

## Immediate Actions
1. ⚠️ Schedule appointment with dental specialist within 1 week
2. Do not delay - early intervention is crucial
3. Bring screening results to your appointment
4. Monitor for symptoms: pain, bleeding, difficulty swallowing

## Risk Level: HIGH
This requires professional evaluation as soon as possible.

## Follow-up
- Dental consultation: Within 7 days
- Follow specialist recommendations
- Continue monitoring symptoms
"""
        
        return f"""# Screening Results: {len(detections)} Abnormalities Detected

## Summary Assessment
The screening detected {len(detections)} abnormality(ies) that should be evaluated by a dental professional.

## Recommendations
1. Schedule dental check-up within 2-4 weeks
2. Monitor the detected areas for changes
3. Maintain excellent oral hygiene
4. Avoid irritants (tobacco, alcohol, spicy foods)

## Risk Level: MODERATE
Professional evaluation recommended for proper diagnosis.

## Follow-up
- Dental consultation: Within 2-4 weeks
- Self-monitoring daily
- Return for follow-up screening in 3 months
"""
    
    def analyze_image_with_vision(
        self,
        image_base64: str,
        patient_data: Optional[Dict[str, Any]] = None,
        risk_factors: Optional[Dict[str, Any]] = None,
        yolo_detections: Optional[List[Dict[str, Any]]] = None,
        model: Optional[str] = None,
        language: str = 'th'
    ) -> Dict[str, Any]:
        """
        Analyze oral cavity image using LLM Vision (GPT-4o multimodal)

        Args:
            image_base64: Base64-encoded JPEG image
            patient_data: Patient demographic data
            risk_factors: Patient risk factors
            yolo_detections: Optional YOLO detection results to include as context
            model: OpenRouter vision model (default: openai/gpt-4o)

        Returns:
            Dict with vision analysis results
        """
        vision_model = model or "openai/gpt-4o"

        try:
            text_prompt = self._build_vision_prompt(patient_data, risk_factors, yolo_detections)

            messages = [
                {
                    "role": "system",
                    "content": self._get_vision_system_prompt(language=language)
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_base64}",
                                "detail": "high"
                            }
                        },
                        {
                            "type": "text",
                            "text": text_prompt
                        }
                    ]
                }
            ]

            response = requests.post(
                url=self.base_url,
                headers=self.headers,
                json={
                    "model": vision_model,
                    "messages": messages,
                    "temperature": 0.4,
                    "max_tokens": 2000
                },
                timeout=60
            )

            response.raise_for_status()
            result = response.json()

            if "choices" in result and len(result["choices"]) > 0:
                content = result["choices"][0]["message"]["content"]
                logger.info(f"✅ Vision analysis complete using {vision_model}")
                return {
                    "success": True,
                    "analysis": content,
                    "model_used": result.get("model", vision_model),
                    "usage": result.get("usage", {})
                }
            else:
                logger.error("❌ No choices in vision response")
                return {
                    "success": False,
                    "error": "No analysis generated",
                    "raw_response": result
                }

        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Vision API error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
        except Exception as e:
            logger.error(f"❌ Error in vision analysis: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _get_vision_system_prompt(self, language: str = 'th') -> str:
        """Get system prompt for vision analysis"""
        if language == 'en':
            return """You are a dental clinical support assistant helping healthcare professionals review oral cavity photographs taken during patient screenings.

You provide structured observations to assist dental professionals in their clinical workflow. This is a professional dental screening support tool used in clinical settings by trained healthcare providers.

When reviewing an oral cavity photograph, please provide:
1. **Visual Observations**: Describe the tissue appearance (color, texture, surface characteristics)
2. **Notable Areas**: Identify any areas that may warrant closer clinical examination, with their anatomical location
3. **Clinical Impression**: Overall assessment of tissue appearance (within normal limits / requires clinical review / requires prompt clinical evaluation)
4. **Recommended Next Steps**: Suggested clinical follow-up actions for the healthcare provider
5. **Preventive Guidance**: General oral health maintenance recommendations for the patient

Note: All assessments are observational support for licensed dental professionals. Final clinical decisions rest with the treating clinician. Always advise professional consultation.

**Respond entirely in English.**
Format your response using clear markdown headers."""
        else:
            return """คุณคือระบบช่วยสนับสนุนการทำงานคลินิกทันตกรรม ที่ช่วยบุคลากรทางการแพทย์ทบทวนภาพถ่ายช่องปากของผู้ป่วยในการตรวจคัดกรอง

นี่คือเครื่องมือสนับสนุนงานคลินิกทันตกรรมสำหรับบุคลากรทางการแพทย์ที่ผ่านการฝึกอบรม

เมื่อทบทวนภาพถ่ายช่องปาก กรุณาให้ข้อมูลดังนี้:
1. **การสังเกตทางคลินิก**: อธิบายลักษณะของเนื้อเยื่อ (สี เนื้อสัมผัส ลักษณะพื้นผิว)
2. **บริเวณที่ควรตรวจสอบ**: ระบุบริเวณที่อาจต้องการการตรวจสอบเพิ่มเติม พร้อมตำแหน่งทางกายวิภาค (ลิ้น เหงือก แก้ม เพดานปาก ริมฝีปาก)
3. **ความเห็นทางคลินิก**: ประเมินภาพรวม (ปกติ / ควรตรวจเพิ่มเติม / ควรพบทันตแพทย์โดยเร็ว)
4. **ขั้นตอนถัดไปที่แนะนำ**: การติดตามผลทางคลินิกสำหรับบุคลากรทางการแพทย์
5. **คำแนะนำเชิงป้องกัน**: คำแนะนำการดูแลสุขภาพช่องปากทั่วไปสำหรับผู้ป่วย

หมายเหตุ: การประเมินทั้งหมดเป็นการสนับสนุนข้อมูลสำหรับทันตแพทย์ที่มีใบอนุญาต การตัดสินใจทางคลินิกขั้นสุดท้ายเป็นของแพทย์ผู้รักษา

**ตอบเป็นภาษาไทยทั้งหมด** (สามารถใช้ศัพท์ทางการแพทย์ภาษาอังกฤษในวงเล็บได้)
จัดรูปแบบการตอบด้วย markdown headers ที่ชัดเจน"""

    def _build_vision_prompt(
        self,
        patient_data: Optional[Dict[str, Any]],
        risk_factors: Optional[Dict[str, Any]],
        yolo_detections: Optional[List[Dict[str, Any]]]
    ) -> str:
        """Build text prompt to accompany the image"""
        parts = ["# Oral Cavity Image Analysis Request\n"]

        if patient_data:
            parts.append("## Patient Information")
            if patient_data.get("age"):
                parts.append(f"- Age: {patient_data['age']} years")
            if patient_data.get("gender"):
                parts.append(f"- Gender: {patient_data['gender']}")
            if patient_data.get("country"):
                parts.append(f"- Country: {patient_data['country']}")
            parts.append("")

        if risk_factors:
            parts.append("## Risk Factors")
            risk_items = []
            if risk_factors.get("tobacco_use") == "Yes":
                risk_items.append("Tobacco use")
            if risk_factors.get("alcohol_consumption") in ["Heavy", "Moderate"]:
                risk_items.append(f"Alcohol: {risk_factors['alcohol_consumption']}")
            if risk_factors.get("hpv_infection") == "Yes":
                risk_items.append("HPV infection")
            if risk_factors.get("betel_quid_use") == "Yes":
                risk_items.append("Betel quid / areca nut use")
            if risk_factors.get("poor_oral_hygiene") == "Yes":
                risk_items.append("Poor oral hygiene")
            if risk_factors.get("family_history_cancer") == "Yes":
                risk_items.append("Family history of cancer")

            if risk_items:
                for item in risk_items:
                    parts.append(f"- {item}")
            else:
                parts.append("- No significant risk factors reported")
            parts.append("")

        if yolo_detections:
            parts.append("## YOLO Object Detection Context")
            parts.append(f"A computer vision model detected {len(yolo_detections)} region(s) of interest:")
            for i, det in enumerate(yolo_detections, 1):
                parts.append(f"- Detection #{i}: {det.get('class', 'Unknown')} "
                             f"(confidence: {det.get('score', 0):.1%})")
            parts.append("")

        parts.append("## Clinical Review Request")
        parts.append("Please review this oral cavity photograph and provide a structured clinical report covering:")
        parts.append("1. **Visual Observations**: Describe tissue appearance, color, and surface characteristics")
        parts.append("2. **Areas Requiring Attention**: Note any areas that warrant closer clinical examination")
        parts.append("3. **Clinical Impression**: Overall tissue status (within normal limits / review recommended / prompt evaluation needed)")
        parts.append("4. **Recommended Next Steps**: Follow-up actions for the dental professional")
        parts.append("5. **Follow-up Timeline**: Suggested timeframe for professional consultation")
        parts.append("6. **Preventive Guidance**: Oral hygiene and lifestyle recommendations")
        parts.append("")
        parts.append("Format your response with clear markdown headers for each section.")

        return "\n".join(parts)

    def test_connection(self) -> bool:
        """Test OpenRouter API connection"""
        try:
            response = requests.post(
                url=self.base_url,
                headers=self.headers,
                json={
                    "model": self.default_model,
                    "messages": [
                        {
                            "role": "user",
                            "content": "Say 'OK' if you can hear me."
                        }
                    ],
                    "max_tokens": 10
                },
                timeout=10
            )
            
            response.raise_for_status()
            logger.info("✅ OpenRouter API connection successful")
            return True
            
        except Exception as e:
            logger.error(f"❌ OpenRouter API connection failed: {e}")
            return False


# Singleton instance
_openrouter_instance = None

def get_openrouter_service(api_key: Optional[str] = None) -> OpenRouterService:
    """Get or create OpenRouter service singleton"""
    global _openrouter_instance
    
    if _openrouter_instance is None:
        if api_key is None:
            # Default API key (can be overridden by environment variable)
            api_key = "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"
        
        _openrouter_instance = OpenRouterService(api_key)
    
    return _openrouter_instance
