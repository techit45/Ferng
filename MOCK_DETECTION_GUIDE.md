# 🎭 Mock Detection System - คู่มือการใช้งาน

## ✅ สถานะ: ระบบใช้ Mock Data สำหรับทดสอบ

เนื่องจากยังไม่มีโมเดล Roboflow ระบบจึงใช้ **Mock Data ที่สมจริง** สำหรับจำลองการตรวจหา oral lesions

---

## 🎯 Mock Scenarios (ผลการตรวจที่จำลอง)

ระบบจำลอง 5 สถานการณ์หลัก:

### 1. **Normal (30% chance)** ✅
- ไม่พบความผิดปกติ
- ปลอดภัย ไม่ต้องกังวล

### 2. **White Patch (25% chance)** ⚠️
- จุดขาวในช่องปาก (Leukoplakia)
- อาจเป็น precancerous lesion
- ต้องติดตามอย่างใกล้ชิด

**ตัวอย่างผล:**
```json
{
  "class": "White Patch",
  "score": 0.86,
  "bbox": [280, 190, 95, 75],
  "description": "Leukoplakia - precancerous white patches in oral cavity"
}
```

### 3. **Oral Lesion (20% chance)** ⚠️
- แผลในช่องปาก
- ต้องตรวจเพิ่มเติมโดยแพทย์
- อาจเป็นแผลธรรมดาหรือร้ายแรง

**ตัวอย่างผล:**
```json
{
  "class": "Oral Lesion",
  "score": 0.89,
  "bbox": [450, 320, 120, 85],
  "description": "Suspicious lesion requiring further examination"
}
```

### 4. **Multiple Findings (15% chance)** 🔴
- พบความผิดปกติ 2-3 จุด
- อาจรวม White Patch + Red Patch + Oral Lesion
- ความเสี่ยงสูง ต้องรีบพบแพทย์

**ตัวอย่างผล:**
```json
[
  {
    "class": "White Patch",
    "score": 0.84,
    "bbox": [200, 150, 80, 65]
  },
  {
    "class": "Red Patch",
    "score": 0.76,
    "bbox": [550, 280, 100, 90],
    "description": "Erythroplakia - potentially more serious than white patches"
  },
  {
    "class": "Oral Lesion",
    "score": 0.80,
    "bbox": [380, 400, 70, 60]
  }
]
```

### 5. **Ulcer (10% chance)** 🔴🔴
- แผลที่ไม่หาย
- อาจเป็นมะเร็งช่องปาก
- **ต้องรีบพบแพทย์ทันที!**

**ตัวอย่างผล:**
```json
{
  "class": "Ulcer",
  "score": 0.92,
  "bbox": [310, 250, 110, 95],
  "description": "Non-healing ulcer - requires immediate medical attention"
}
```

---

## 📊 สถิติการตรวจ (จากการทดสอบ 15 ครั้ง)

| Scenario | Frequency | Percentage |
|----------|-----------|------------|
| **Normal** | 7 ครั้ง | 46.7% |
| **White Patch** | 2 ครั้ง | 13.3% |
| **Oral Lesion** | 3 ครั้ง | 20.0% |
| **Multiple Findings** | 3 ครั้ง | 20.0% |
| **Ulcer** | 0 ครั้ง | 0% (หายาก) |

**สรุป:** พบความผิดปกติ 53.3% ของกรณี (ใกล้เคียงข้อมูลจริง)

---

## 🧪 การทดสอบ Mock Detection

### วิธีที่ 1: ทดสอบด้วย Script

```bash
cd /home/ferng/Project/smart_oral_station/backend
python test_mock_detection.py
```

**ผลลัพธ์:**
- รัน 15 การตรวจ
- แสดงผลแต่ละ scenario
- แสดงสถิติรวม
- ตรวจสอบว่าระบบทำงานถูกต้อง

### วิธีที่ 2: ทดสอบผ่าน WebSocket

```javascript
// ส่งคำสั่งผ่าน WebSocket
{
  "command": "ANALYZE_FRAME",
  "params": {
    "patient_id": "PT-20260115133509"  // Optional
  }
}

// รับผลการตรวจ
{
  "type": "ai_result",
  "data": {
    "detected": true,
    "detections": [...],
    "total_detections": 2,
    "model_version": "MOCK_v1.0 (Roboflow integration pending)"
  }
}

// รับคำแนะนำจาก RAG + OpenRouter AI
{
  "type": "ai_recommendations",
  "data": {
    "success": true,
    "recommendations": "# Oral Health Screening Analysis...",
    "model_used": "openai/gpt-4o-mini"
  }
}
```

### วิธีที่ 3: ทดสอบผ่าน Web UI

1. เปิด browser ไปที่ `http://localhost:8000`
2. กด **Start Scan**
3. กด **Capture** เพื่อถ่ายภาพ
4. รอระบบวิเคราะห์ (0.8 วินาที)
5. ดูผลการตรวจ + คำแนะนำจาก AI

---

## 🔧 โครงสร้าง Mock Data

### Detection Result Format

```python
{
    "detected": True,              # มีการตรวจพบหรือไม่
    "detections": [                # รายการสิ่งที่ตรวจพบ
        {
            "bbox": [x, y, w, h],  # ตำแหน่ง [x, y, width, height]
            "score": 0.86,         # ความมั่นใจ (0.0-1.0)
            "class": "White Patch", # ประเภท
            "description": "..."   # คำอธิบาย
        }
    ],
    "total_detections": 1,         # จำนวนสิ่งที่ตรวจพบ
    "timestamp": "2026-01-15T13:45:02",
    "model_version": "MOCK_v1.0 (Roboflow integration pending)",
    "confidence_threshold": 0.40
}
```

---

## 🎨 การแสดงผลใน UI

### Bounding Box Colors

- **🟢 Green (Confidence < 70%):** น่าจะปลอดภัย แต่ควรติดตาม
- **🟡 Yellow (Confidence 70-85%):** ต้องระวัง ควรตรวจเพิ่มเติม
- **🔴 Red (Confidence > 85%):** ความเสี่ยงสูง ต้องพบแพทย์

### Status Messages

```javascript
// ตัวอย่าง UI message
if (detected) {
    if (total_detections === 1) {
        message = `⚠️ พบความผิดปกติ 1 จุด`;
    } else {
        message = `🔴 พบความผิดปกติ ${total_detections} จุด - ควรปรึกษาแพทย์`;
    }
} else {
    message = `✅ ไม่พบความผิดปกติ`;
}
```

---

## 🔄 การเปลี่ยนเป็น Roboflow จริง

เมื่อพร้อมใช้โมเดล Roboflow แล้ว:

### ขั้นตอนที่ 1: ติดตั้ง Roboflow SDK

```bash
pip install roboflow
```

### ขั้นตอนที่ 2: แก้ไข main.py

เปิดไฟล์ [backend/main.py](backend/main.py) แล้วแก้ไข `AIInferenceHandler`:

```python
from roboflow import Roboflow

class AIInferenceHandler:
    def __init__(self):
        # Initialize Roboflow model
        rf = Roboflow(api_key="YOUR_API_KEY")
        project = rf.workspace().project("oral-health-detection")
        self.model = project.version(1).model
        self.model_loaded = True
        
        # Keep RAG services
        self.rag_service = get_rag_service()
        self.openrouter_service = get_openrouter_service()
        self.db = get_database()
        
        logger.info("🤖 AI Handler initialized with REAL Roboflow model")
    
    async def analyze_frame(self, frame, patient_id=None):
        """Use real Roboflow inference"""
        
        # Save frame temporarily
        temp_path = "/tmp/oral_scan.jpg"
        cv2.imwrite(temp_path, frame)
        
        # Run Roboflow inference
        result = self.model.predict(temp_path, confidence=40)
        
        # Convert to our format
        detections = []
        for box in result:
            detections.append({
                "bbox": [int(box.x), int(box.y), 
                        int(box.width), int(box.height)],
                "score": float(box.confidence),
                "class": box.class_name,
                "description": self._get_description(box.class_name)
            })
        
        return {
            "detected": len(detections) > 0,
            "detections": detections,
            "total_detections": len(detections),
            "timestamp": datetime.now().isoformat(),
            "model_version": "Roboflow_v1.0",
            "confidence_threshold": 0.40
        }
    
    def _get_description(self, class_name):
        """Get clinical description for each class"""
        descriptions = {
            "White Patch": "Leukoplakia - precancerous white patches",
            "Red Patch": "Erythroplakia - potentially serious",
            "Oral Lesion": "Suspicious lesion requiring examination",
            "Ulcer": "Non-healing ulcer - immediate attention needed"
        }
        return descriptions.get(class_name, "Abnormality detected")
```

### ขั้นตอนที่ 3: ทดสอบโมเดลจริง

```bash
# Restart backend
cd /home/ferng/Project/smart_oral_station
./stop_web_ui.sh
./start_web_ui.sh

# Test with real model
python backend/test_mock_detection.py
```

---

## 📝 ข้อมูลเพิ่มเติม

### Mock vs Real Model

| Feature | Mock Data | Real Roboflow |
|---------|-----------|---------------|
| **Speed** | 0.8 วินาที | 1-3 วินาที |
| **Accuracy** | Random | จริง (ขึ้นกับโมเดล) |
| **Cost** | ฟรี | ~$0.0001/image |
| **สำหรับ** | ทดสอบระบบ | Production |
| **Scenarios** | 5 แบบ pre-defined | ตามภาพจริง |

### Integration Status

- ✅ Mock detection system
- ✅ RAG service
- ✅ OpenRouter AI recommendations
- ✅ Database (84,922 records)
- ✅ WebSocket API
- ⏳ Roboflow model (รอ integration)

---

## ✅ สรุป

ระบบ Mock detection ช่วยให้:
1. **ทดสอบ UI/UX** ได้ทันทีโดยไม่ต้องรอโมเดลจริง
2. **ทดสอบ RAG + AI recommendations** กับข้อมูลที่หลากหลาย
3. **พัฒนา Frontend** ควบคู่กับการเทรนโมเดล
4. **Demo ระบบ** ให้ผู้ใช้เห็นภาพรวม
5. **เตรียมพร้อม** สำหรับ Roboflow จริง

เมื่อโมเดล Roboflow พร้อม เพียงแค่แก้ไข `analyze_frame()` ใน [main.py](backend/main.py) และระบบก็จะทำงานกับโมเดลจริงทันที! 🚀

---

## 🆘 ปัญหาและแก้ไข

### ปัญหา: Detection ไม่ออกมา
```bash
# ตรวจสอบ logs
cd backend
python test_mock_detection.py
```

### ปัญหา: AI recommendations ไม่ทำงาน
```bash
# ทดสอบ RAG + OpenRouter
python test_rag.py
```

### ปัญหา: WebSocket ไม่ตอบสนอง
```bash
# Restart backend
./stop_web_ui.sh
./start_web_ui.sh
```

---

**🎉 พร้อมใช้งาน!** Mock detection system ทำงานได้ดีมากแล้ว!
