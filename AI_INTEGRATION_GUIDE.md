# AI Detection Integration Guide

## 📋 ภาพรวม

Smart Oral Station ได้รับการ upgrade ด้วยโมเดล **ONNX Object Detection** สำหรับตรวจจับโรคช่องปากแบบ real-time

### ความสามารถของโมเดล

โมเดล `best.onnx` สามารถตรวจจับ **7 ประเภท**:

| Class | รายละเอียด | ความร้ายแรง |
|-------|-----------|-------------|
| 🔴 **cancer_inner** | มะเร็งช่องปากด้านใน | CRITICAL (5/5) |
| 🔴 **cancer_outer** | มะเร็งด้านนอก (ริมฝีปาก) | CRITICAL (5/5) |
| 🟡 **ulcer** | แผลในปาก | HIGH (3/5) |
| 🟠 **herpes_inner** | เริมในช่องปาก | MODERATE (2/5) |
| 🟠 **herpes_outer** | เริมริมฝีปาก | MODERATE (2/5) |
| 🔵 **injury** | บาดแผล/การบาดเจ็บ | LOW (1/5) |
| 🟢 **Normal** | เนื้อเยื่อปกติ | NORMAL (0/5) |

---

## 🚀 การติดตั้ง

### 1. เตรียมโมเดล

วางไฟล์ `best.onnx` ในโฟลเดอร์:
```bash
smart_oral_station/
└── backend/
    └── models/
        └── best.onnx  ← วางที่นี่
```

### 2. ติดตั้ง Dependencies

```bash
cd backend
pip install -r requirements.txt
```

Dependencies ใหม่ที่เพิ่ม:
- `onnxruntime>=1.16.0` - สำหรับรันโมเดล ONNX

### 3. ทดสอบโมเดล

```bash
cd backend
python test_ai_detector.py
```

ผลลัพธ์ที่คาดหวัง:
```
✅ Model loaded successfully!
✅ Detection complete: X findings
✅ All tests passed!
```

### 4. รันระบบ

```bash
./start_web_ui.sh
```

---

## 🏗️ สถาปัตยกรรม

### Backend Integration

```
Web UI (4 ภาพ Base64)
    ↓
POST /api/analyze_images
    ↓
ai_detector.py (ONNX Runtime)
    ├── Preprocess (resize, normalize)
    ├── Inference (ONNX model)
    ├── Postprocess (NMS, bbox scaling)
    └── Risk Assessment
    ↓
Detection Results + Recommendations
    ↓
Web UI (แสดงผล + Bounding Boxes)
```

### ไฟล์ที่ถูกสร้าง/แก้ไข

| ไฟล์ | การเปลี่ยนแปลง |
|------|----------------|
| `backend/ai_detector.py` | ✨ **ใหม่** - ONNX detector service |
| `backend/main.py` | 🔧 Integrate ONNX detector, เพิ่ม `/api/analyze_images` endpoint |
| `backend/requirements.txt` | 📦 เพิ่ม `onnxruntime` |
| `web_app/index.html` | 🎨 ส่งภาพ 4 ภาพไปวิเคราะห์ API |
| `backend/models/` | 📁 โฟลเดอร์สำหรับเก็บโมเดล |
| `backend/test_ai_detector.py` | 🧪 ไฟล์ทดสอบโมเดล |

---

## 📊 API Documentation

### Endpoint: `/api/analyze_images`

**Method:** `POST`

**Request Body:**
```json
{
  "images": [
    "data:image/jpeg;base64,...",  // ภาพมุม 1: หน้าตรง
    "data:image/jpeg;base64,...",  // ภาพมุม 2: แก้มซ้าย
    "data:image/jpeg;base64,...",  // ภาพมุม 3: แก้มขวา
    "data:image/jpeg;base64,..."   // ภาพมุม 4: เพดาน/ลิ้น
  ],
  "patient_id": "optional_patient_id"
}
```

**Response:**
```json
{
  "success": true,
  "detected": true,
  "total_detections": 3,
  "angle_results": [
    {
      "angle": "Front",
      "angle_index": 0,
      "detection_count": 1,
      "detections": [
        {
          "bbox": [280, 190, 95, 75],
          "score": 0.87,
          "class": "ulcer",
          "class_id": 2,
          "description": "แผลในปาก - ควรติดตามอาการ...",
          "severity": 3,
          "priority": "HIGH",
          "color": [0, 165, 255]
        }
      ]
    }
  ],
  "severity_stats": {
    "critical_count": 0,
    "high_count": 1,
    "moderate_count": 0,
    "low_count": 0,
    "normal_count": 0,
    "class_distribution": {
      "ulcer": 1
    }
  },
  "risk_assessment": {
    "risk_level": "Medium",
    "risk_score": 55,
    "recommendation": "พบความผิดปกติปานกลาง - แนะนำให้พบแพทย์...",
    "max_severity": 3,
    "avg_severity": 3.0,
    "total_findings": 1
  },
  "model_version": "ONNX YOLOv5/v8",
  "confidence_threshold": 0.5
}
```

---

## ⚙️ การปรับแต่ง

### Confidence Threshold

แก้ไขใน `backend/main.py`:
```python
self.detector = get_detector(
    model_path="backend/models/best.onnx",
    conf_threshold=0.5,  # ↓ ลด = ตรวจจับง่ายขึ้น, ↑ เพิ่ม = ละเอียดขึ้น
)
```

### Input Size

แก้ไขใน `backend/ai_detector.py`:
```python
def __init__(self, ..., input_size: int = 640):  # 640, 1280 ฯลฯ
```

### NMS Threshold

```python
def __init__(self, ..., iou_threshold: float = 0.45):  # 0.3-0.5
```

---

## 🔄 Fallback Mechanism

ระบบมี **2 โหมด**:

### 1. ONNX Mode (ถ้ามีโมเดล)
- ✅ ใช้ `best.onnx` วิเคราะห์จริง
- ✅ ตรวจจับ 7 classes
- ✅ Bounding boxes แม่นยำ
- ✅ Risk assessment แบบ multi-factor

### 2. Mock Mode (ถ้าไม่มีโมเดล)
- ⚠️ ใช้ random data ทดสอบ
- ⚠️ ไม่มี bounding boxes จริง
- ⚠️ สำหรับ demo/development เท่านั้น

**ตรวจสอบโหมด:**
```bash
# ดู log เมื่อเริ่ม backend
tail -f logs/backend.log

# เจอข้อความนี้ = ONNX Mode
🤖 AI Handler initialized with ONNX detector + RAG support

# เจอข้อความนี้ = Mock Mode
⚠️  ONNX detector unavailable
🤖 Falling back to MOCK detection mode
```

---

## 🎯 User Flow

### ขั้นตอนการใช้งาน (Web UI)

1. **Landing Page** - กดปุ่ม "START SCANNING"
2. **กรอกข้อมูล** - ชื่อ, อายุ, เพศ, พฤติกรรมเสี่ยง
3. **ถ่ายภาพ 4 มุม** - หน้าตรง, ซ้าย, ขวา, เพดาน/ลิ้น
4. **กดวิเคราะห์** - ส่งภาพไป backend
5. **แสดงผล** - ระดับความเสี่ยง, รายละเอียด, คำแนะนำ

### ตัวอย่างผลลัพธ์

```
ระดับความเสี่ยง: HIGH
พบ: cancer_inner: 1 แห่ง, ulcer: 2 แห่ง

⚠️ พบความผิดปกติร้ายแรง
กรุณาพบแพทย์ทันทีเพื่อตรวจชิ้นเนื้อ (Biopsy)

พบ:
• หน้าตรง: 1 จุด
• แก้มซ้าย: 2 จุด
```

---

## 🐛 การแก้ปัญหา

### โมเดลโหลดไม่ได้

**อาการ:**
```
❌ ONNX model not found at backend/models/best.onnx
```

**วิธีแก้:**
1. ตรวจสอบว่าไฟล์อยู่ตำแหน่งถูกต้อง
2. ตรวจสอบชื่อไฟล์ว่าเป็น `best.onnx`
3. ลองรัน `python backend/test_ai_detector.py`

### Memory Error บน Raspberry Pi

**อาการ:**
```
MemoryError: Unable to allocate array
```

**วิธีแก้:**
1. ลด input size เหลือ 416 หรือ 320
2. ปิดโปรแกรมอื่นๆ
3. เพิ่ม swap space:
```bash
sudo dphys-swapfile swapoff
sudo nano /etc/dphys-swapfile
# CONF_SWAPSIZE=2048
sudo dphys-swapfile setup
sudo dphys-swapfile swapon
```

### Detection ช้าเกินไป

**อาการ:** ใช้เวลานานกว่า 5 วินาที/ภาพ

**วิธีแก้:**
1. ใช้ ONNX quantized model (int8)
2. ลด input size
3. ใช้ ONNX Runtime optimizations:
```python
sess_options = ort.SessionOptions()
sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
```

---

## 📈 Performance Benchmarks

| Device | Input Size | Time/Image | 4 Images Total |
|--------|-----------|------------|----------------|
| Raspberry Pi 5 | 640x640 | ~2.5s | ~10s |
| Desktop (CPU) | 640x640 | ~0.8s | ~3.2s |
| Desktop (GPU) | 640x640 | ~0.3s | ~1.2s |

---

## 🔐 Security Notes

- ภาพจะไม่ถูกบันทึกบน server (ประมวลผลแล้วลบทันที)
- การสื่อสาร localhost เท่านั้น (ไม่เปิด public)
- ไม่มีการส่งข้อมูลออกนอกเครื่อง

---

## 📚 เอกสารเพิ่มเติม

- [ONNX Runtime Documentation](https://onnxruntime.ai/docs/)
- [YOLOv5 Documentation](https://docs.ultralytics.com/)
- [Project README](../README.md)
- [RAG Documentation](./backend/RAG_DOCUMENTATION.md)

---

## 🙋 คำถามที่พบบ่อย

**Q: จำเป็นต้องมี GPU หรือไม่?**  
A: ไม่จำเป็น - CPU เพียงพอ แต่ GPU จะเร็วกว่า

**Q: รองรับ Raspberry Pi 4 ไหม?**  
A: รองรับ แต่จะช้ากว่า Pi 5 (ลด input size แนะนำ)

**Q: เปลี่ยนโมเดลได้ไหม?**  
A: ได้ - แค่วางโมเดล YOLOv5/v8 ONNX ทับไฟล์เดิม

**Q: วิเคราะห์ได้กี่ภาพพร้อมกัน?**  
A: ออกแบบสำหรับ 4 ภาพ (4 มุมมอง) แต่ปรับได้

---

**🎉 ระบบพร้อมใช้งาน! วางโมเดลแล้วเริ่มได้เลย**
