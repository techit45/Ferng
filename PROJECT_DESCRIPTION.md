# Smart Oral Station — รายละเอียดโปรเจคฉบับสมบูรณ์
> เอกสารนี้จัดทำเพื่อใช้กับ NotebookLM สำหรับการวิเคราะห์และนำเสนอโปรเจค

---

## 1. ภาพรวมโปรเจค (Project Overview)

**ชื่อโปรเจค:** Smart Oral Station
**ประเภท:** อุปกรณ์คัดกรองมะเร็งช่องปากอัจฉริยะด้วย AI
**Platform:** Raspberry Pi 5 + Web Application
**ภาษาหลัก:** Python (Backend), JavaScript/HTML (Frontend)
**Framework:** FastAPI (Backend), Vanilla JS + Tailwind CSS (Frontend)

### ความเป็นมาและแรงจูงใจ

มะเร็งช่องปากเป็นหนึ่งในมะเร็งที่พบบ่อยในไทยและอาเซียน โดยเฉพาะในกลุ่มที่มีพฤติกรรมเสี่ยง เช่น สูบบุหรี่ ดื่มแอลกอฮอล์ เคี้ยวหมาก การตรวจพบในระยะแรก (Stage I) มีอัตรารอดชีวิต 5 ปีสูงถึง 80% แต่ในความเป็นจริงผู้ป่วยส่วนใหญ่กว่า 90% ตรวจพบในระยะลุกลาม เนื่องจาก:

- การตรวจต้องอาศัยทันตแพทย์เฉพาะทาง ซึ่งมีจำกัดในพื้นที่ห่างไกล
- ค่าใช้จ่ายในการตรวจสูง
- ประชาชนไม่รับรู้อาการในระยะแรก
- ระบบสาธารณสุขไม่มีเครื่องมือคัดกรองที่พกพาได้และใช้งานง่าย

Smart Oral Station ถูกออกแบบให้เป็นอุปกรณ์คัดกรองที่:
1. ใช้งานได้โดยเจ้าหน้าที่สาธารณสุขทั่วไป ไม่ต้องเป็นทันตแพทย์
2. ราคาประหยัด สามารถติดตั้งใน รพ.สต. ได้
3. วิเคราะห์ด้วย AI แบบ Real-time
4. ให้คำแนะนำเฉพาะบุคคลโดย LLM (Large Language Model)

---

## 2. สถาปัตยกรรมระบบ (System Architecture)

### 2.1 ภาพรวมการทำงาน

```
[กล้อง USB/Pi Camera]
       ↓ ภาพดิบ
[Raspberry Pi 5]
       ↓
[Backend: FastAPI + Python]
  ├── Video Stream Handler   → ส่งภาพ Live ผ่าน WebSocket
  ├── AI Inference Engine    → ตรวจจับรอยโรคด้วย YOLO/Cloud API
  ├── Image Preprocessor     → ปรับปรุงคุณภาพภาพก่อนวิเคราะห์
  ├── OpenRouter Service     → ส่งภาพ/ผลการวิเคราะห์ไปยัง GPT-4o
  ├── RAG Service            → ดึงบริบทจากฐานข้อมูล 84,922 เคส
  ├── Hardware Controller    → ควบคุม GPIO (UV Sterilization)
  └── SQLite Database        → เก็บข้อมูลผู้ป่วยและผลการตรวจ
       ↓ WebSocket / HTTP
[Web Browser (UI)]
  ├── หน้าหลัก: ระบบสถานะ + UV Control
  ├── ฟอร์มข้อมูลผู้ป่วย (อายุ, เพศ, พฤติกรรมเสี่ยง)
  ├── ถ่ายภาพ 4 มุม (กล้อง Backend)
  ├── หน้าผลลัพธ์ + Detection Overlay
  └── GPT-4o Vision Analysis Panel
```

### 2.2 โครงสร้างไฟล์

```
smart_oral_station/
├── backend/
│   ├── main.py                  # Server หลัก (1,400+ บรรทัด)
│   ├── tflite_detector.py       # Cloud API Detector (wraps YOLO)
│   ├── ai_detector.py           # ONNX Detector พร้อม multi-angle
│   ├── openrouter_service.py    # LLM Integration (GPT-4o / GPT-4o-mini)
│   ├── rag_service.py           # RAG context builder
│   ├── image_preprocessor.py   # Pipeline ปรับปรุงภาพ
│   ├── advanced_enhancer.py    # Enhancement สำหรับภาพพร่ามาก
│   ├── database.py             # SQLite ORM
│   └── models/                 # ไฟล์ AI model (best.onnx, best.tflite)
├── web_app/
│   ├── index.html              # UI หลัก (97KB)
│   ├── app.js                  # SmartOralStationApp class
│   ├── multi_angle.js          # โมดูลถ่ายภาพ 4 มุม + analysis
│   └── styles.css
└── [Documentation files]
```

---

## 3. ระบบ AI และการตรวจจับ (AI Detection System)

### 3.1 ประเภทรอยโรคที่ตรวจจับได้ 7 ประเภท

| Class | ชื่อภาษาไทย | ระดับความรุนแรง |
|-------|------------|----------------|
| `cancer_inner` | มะเร็งช่องปากด้านใน | CRITICAL (สีแดง) |
| `cancer_outer` | มะเร็งด้านนอก | CRITICAL (สีแดง) |
| `ulcer` | แผลในปาก | HIGH (สีส้ม) |
| `herpes_inner` | เริมด้านใน | MODERATE (สีเหลือง) |
| `herpes_outer` | เริมด้านนอก | MODERATE (สีเหลือง) |
| `injury` | บาดแผล | LOW (สีฟ้า) |
| `Normal` | ปกติ | NORMAL (สีเขียว) |

### 3.2 โมเดล AI ที่ใช้

**Primary Model: YOLOv8 ผ่าน Cloud API**
- URL: `https://predict-69797bcf60ed927476e8-dproatj77a-as.a.run.app/predict`
- Input: Base64-encoded JPEG image
- Output: Detection results with bounding boxes + confidence scores
- Confidence threshold: 0.25
- IoU threshold: 0.7 (Non-Maximum Suppression)

**Secondary Model (Local): ONNX YOLOv8**
- ไฟล์: `backend/models/best.onnx`
- Input size: 640×640 pixels
- Runtime: ONNX Runtime (x86) หรือ OpenCV DNN (ARM/Pi)
- ใช้เป็น fallback เมื่อไม่มี internet

**LLM Vision: GPT-4o Multimodal**
- API: OpenRouter (`openai/gpt-4o`)
- ส่งภาพ base64 + ข้อมูลผู้ป่วย + risk factors
- ได้รับการวิเคราะห์เชิงลึกและคำแนะนำ
- ใช้สำหรับ second opinion และ detailed explanation

**LLM Recommendations: GPT-4o-mini**
- API: OpenRouter (`openai/gpt-4o-mini`)
- ส่ง detection results เป็น text prompt
- สร้างรายงานผลการตรวจแบบ structured markdown
- Fallback: ใช้ template-based recommendations

### 3.3 Pipeline การวิเคราะห์ภาพ

```
ภาพดิบจากกล้อง
    ↓
[Image Preprocessor]
  1. CLAHE (Contrast Limited Adaptive Histogram Equalization)
     - ปรับ contrast ใน LAB color space
     - clipLimit=2.0, tileGridSize=(8,8)
  2. Unsharp Masking (Sharpening)
     - Gaussian blur → แล้วลบออกจากต้นฉบับ
     - strength=1.5x
  3. Color Correction
     - Red channel ×1.1 (เพิ่มความชัดของเนื้อเยื่อ)
     - Blue channel ×0.95
    ↓
[AI Detector: YOLO Cloud API]
  - เข้ารหัส JPEG (quality=85)
  - ส่ง HTTP POST พร้อม base64
  - รับ JSON: {detections: [{class, score, bbox}]}
    ↓
[RAG Context Builder]
  - ดึงข้อมูลผู้ป่วยจาก database
  - ดึง statistics จาก 84,922 dataset records
  - สร้าง context string
    ↓
[OpenRouter LLM]
  - สร้าง detailed recommendations
  - ประเมิน risk level
  - ให้คำแนะนำเป็น markdown
    ↓
ผลลัพธ์ส่งกลับ frontend ผ่าน WebSocket
```

### 3.4 Multi-Angle Analysis (4 มุม)

ระบบถ่ายภาพ 4 มุมเพื่อครอบคลุมช่องปากทั้งหมด:

| มุม | Index | บริเวณที่ครอบคลุม |
|-----|-------|-----------------|
| หน้าตรง | 0 | ริมฝีปาก, ฟันหน้า, เหงือก |
| แก้มซ้าย | 1 | เยื่อบุแก้มซ้าย, ด้านข้าง |
| แก้มขวา | 2 | เยื่อบุแก้มขวา, ด้านข้าง |
| เพดาน/ลิ้น | 3 | เพดานปาก, ลิ้น, ใต้ลิ้น |

แต่ละมุมจะถูกวิเคราะห์แยกกัน แล้วรวมผลเพื่อประเมิน Risk Level รวม:
- **Low:** ไม่พบรอยโรค หรือพบ Normal เท่านั้น
- **Medium:** พบ injury หรือ herpes
- **High:** พบ ulcer
- **Critical:** พบ cancer_inner หรือ cancer_outer

---

## 4. Backend API (FastAPI)

### 4.1 REST Endpoints

| Endpoint | Method | คำอธิบาย |
|----------|--------|----------|
| `/` | GET | Serve index.html (no-cache header) |
| `/api/status` | GET | สถานะระบบ (camera, AI, UV, scan) |
| `/api/hardware/home` | POST | คืนสถานะ hardware สู่ค่าเริ่มต้น |
| `/api/analyze_images` | POST | วิเคราะห์ 4 ภาพพร้อมกัน (YOLO) |
| `/api/analyze_with_llm` | POST | วิเคราะห์ภาพด้วย GPT-4o Vision |
| `/results/{reference_id}` | GET | ดูผลการตรวจผ่าน QR Code |

**POST /api/analyze_images — Request Body:**
```json
{
  "images": ["base64_img_0", "base64_img_1", "base64_img_2", "base64_img_3"],
  "patient_id": "optional_string"
}
```

**POST /api/analyze_images — Response:**
```json
{
  "success": true,
  "total_detections": 2,
  "angle_results": [
    {
      "angle_index": 0,
      "angle_name": "Front",
      "detection_count": 1,
      "detections": [{"class": "ulcer", "score": 0.82, "bbox": [x, y, w, h]}]
    }
  ],
  "risk_assessment": {
    "risk_level": "High",
    "risk_score": 75,
    "recommendation": "พบรอยโรค ควรปรึกษาทันตแพทย์..."
  },
  "severity_stats": {
    "class_distribution": {"ulcer": 2},
    "max_confidence": 0.82
  }
}
```

**POST /api/analyze_with_llm — Request Body:**
```json
{
  "image": "base64_or_data_url",
  "patient_data": {"age": 45, "gender": "Male", "country": "Thailand"},
  "risk_factors": {
    "tobacco_use": "Yes",
    "alcohol_consumption": "Moderate",
    "betel_quid_use": "No"
  },
  "yolo_detections": [{"class": "ulcer", "score": 0.82}]
}
```

### 4.2 WebSocket Endpoint (`/ws`)

WebSocket รับ/ส่งข้อความ JSON format:

**Commands จาก Client → Server:**
```json
{"command": "COMMAND_NAME", "params": {}, "image": "optional_base64"}
```

**Commands ที่รองรับ:**

| Command | Params | Description |
|---------|--------|-------------|
| `START_SCAN` | - | เริ่ม video streaming |
| `STOP_SCAN` | - | หยุด streaming |
| `RECONNECT_CAMERA` | - | reconnect กล้อง |
| `GET_STATUS` | - | ขอสถานะระบบ |
| `ANALYZE_FRAME` | patient_id | วิเคราะห์ frame ปัจจุบัน |
| `GET_RECOMMENDATIONS` | detection_results, patient_id | สร้างคำแนะนำ |
| `ANALYZE_MULTI_ANGLE` | images[4], patient_id | วิเคราะห์ 4 ภาพ |
| `ANALYZE_WITH_LLM` | image, params{patient_data, risk_factors} | GPT-4o Vision |
| `TOGGLE_UV` | active: bool | เปิด/ปิด UV |
| `GET_SERVER_ADDRESS` | - | รับ IP สำหรับ QR Code |

**Responses จาก Server → Client:**

| Type | Data | Description |
|------|------|-------------|
| `video_frame` | {frame: base64_jpeg} | Live video ~30 FPS |
| `ai_result` | {detections, detected} | ผลการตรวจ YOLO |
| `ai_recommendations` | {recommendations, model_used} | คำแนะนำจาก LLM |
| `multi_angle_result` | {angle_results, risk_assessment, ...} | ผล 4 มุม |
| `llm_vision_result` | {success, analysis, model_used} | GPT-4o Vision result |
| `llm_vision_progress` | {status, message} | Loading state |
| `uv_status` | {uv_active: bool} | สถานะ UV relay |
| `status` | {system_ready, camera, ai, ...} | สถานะระบบ |
| `error` | {message} | Error message |

---

## 5. Hardware Controller

### 5.1 Raspberry Pi 5 — GPIO Configuration

**สำคัญมาก:** Raspberry Pi 5 ใช้ chip RP1 ใหม่ ต้องใช้ `rpi-lgpio` แทน `RPi.GPIO`

```bash
# Installation command for Pi 5:
pip uninstall RPi.GPIO
pip install rpi-lgpio
```

ถ้าใช้ `RPi.GPIO` กับ Pi 5 จะเกิด error:
```
Cannot determine SOC peripheral base address
```

### 5.2 UV Sterilization Control

| รายละเอียด | ค่า |
|-----------|-----|
| GPIO Pin | GPIO 17 (Physical Pin 11) |
| Relay Type | Active-LOW |
| Turn ON | GPIO.LOW |
| Turn OFF | GPIO.HIGH |
| Default state | OFF (GPIO.HIGH) |

**Logic:**
```python
if active:
    GPIO.output(17, GPIO.LOW)   # Turn ON (relay closes circuit)
else:
    GPIO.output(17, GPIO.HIGH)  # Turn OFF (relay opens circuit)
```

### 5.3 Hardware ที่รองรับ

| Hardware | Control | Purpose |
|----------|---------|---------|
| UV Light | GPIO 17 (Active-LOW relay) | ฆ่าเชื้อโรคก่อน/หลังการตรวจ |
| USB Camera | OpenCV V4L2 | ถ่ายภาพช่องปาก |

**Simulation Mode:** ถ้าไม่มี GPIO (เช่น รันบน PC) ระบบจะเข้า simulation mode โดยอัตโนมัติ

### 5.4 Camera Setup

ระบบค้นหากล้องโดยลองดัชนี 19-25 (Pi Camera) แล้ว 0-5 (USB Camera):

```python
# Camera settings (optimized for oral examination):
cv2.CAP_PROP_FRAME_WIDTH = 1280
cv2.CAP_PROP_FRAME_HEIGHT = 720
cv2.CAP_PROP_FPS = 30
cv2.CAP_PROP_AUTOFOCUS = 0      # Manual focus
cv2.CAP_PROP_FOCUS = 30         # Close-up focus
cv2.CAP_PROP_AUTO_EXPOSURE = 1  # Auto exposure
cv2.CAP_PROP_EXPOSURE = -7
cv2.CAP_PROP_BRIGHTNESS = 100
cv2.CAP_PROP_CONTRAST = 40
cv2.CAP_PROP_SATURATION = 65
cv2.CAP_PROP_SHARPNESS = 130
```

---

## 6. Database Schema (SQLite)

**ไฟล์:** `smart_oral_station.db`

### 6.1 ตาราง `patients`
```sql
CREATE TABLE patients (
    patient_id   TEXT PRIMARY KEY,
    name         TEXT,
    age          INTEGER,
    gender       TEXT,      -- 'Male', 'Female', 'Other'
    country      TEXT,
    phone        TEXT,
    email        TEXT,
    created_at   TIMESTAMP
)
```

### 6.2 ตาราง `risk_factors`
```sql
CREATE TABLE risk_factors (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id           TEXT REFERENCES patients,
    tobacco_use          TEXT,    -- 'Yes', 'No'
    alcohol_consumption  TEXT,    -- 'None', 'Moderate', 'Heavy'
    hpv_infection        TEXT,    -- 'Yes', 'No', 'Unknown'
    betel_quid_use       TEXT,    -- 'Yes', 'No'
    sun_exposure         TEXT,
    poor_oral_hygiene    TEXT,    -- 'Yes', 'No'
    diet_low_fruits      TEXT,
    family_history_cancer TEXT,
    immune_compromised   TEXT,
    recorded_at          TIMESTAMP
)
```

### 6.3 ตาราง `screening_results`
```sql
CREATE TABLE screening_results (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    reference_id         TEXT UNIQUE,      -- e.g. "SOS-1709123456-0042"
    patient_id           TEXT REFERENCES patients,
    scan_date            TIMESTAMP,
    scan_duration        INTEGER,          -- seconds
    total_detections     INTEGER,
    high_priority_count  INTEGER,
    overall_status       TEXT,             -- 'Healthy', 'Monitor', 'Requires Attention'
    detections_json      TEXT,             -- JSON array of all detections
    image_path           TEXT,             -- path to saved images
    notes                TEXT
)
```

### 6.4 ตาราง `ai_predictions`
```sql
CREATE TABLE ai_predictions (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    screening_id        INTEGER REFERENCES screening_results,
    model_version       TEXT,
    prediction_class    TEXT,       -- class with highest confidence
    confidence_score    REAL,
    risk_score          REAL,       -- 0-100
    recommendations_json TEXT,      -- JSON from OpenRouter
    created_at          TIMESTAMP
)
```

### 6.5 ตาราง `dataset_records` (Kaggle Dataset)
```sql
CREATE TABLE dataset_records (
    id                   INTEGER PRIMARY KEY,
    age                  INTEGER,
    gender               TEXT,
    country              TEXT,
    tobacco_use          TEXT,
    alcohol_use          TEXT,
    hpv_infection        TEXT,
    betel_quid_use       TEXT,
    family_history       TEXT,
    oral_hygiene_level   TEXT,
    diet_quality         TEXT,
    sun_exposure         TEXT,
    immune_compromised   TEXT,
    oral_cancer          INTEGER,   -- 0 or 1
    oral_cancer_stage    TEXT,
    treatment_type       TEXT,
    survival_rate        REAL,
    early_detection      TEXT
)
-- Total records: 84,922 cases
```

---

## 7. RAG Service (Retrieval-Augmented Generation)

RAG Service ทำหน้าที่ดึงข้อมูลจากฐานข้อมูลเพื่อให้บริบทแก่ LLM

### ข้อมูลที่ดึงมา:

**1. ข้อมูลผู้ป่วย (Patient Context)**
```
ผู้ป่วยอายุ 45 ปี เพศชาย
ปัจจัยเสี่ยง: สูบบุหรี่, ดื่มแอลกอฮอล์ปานกลาง
ประวัติการตรวจ: 3 ครั้ง (ครั้งล่าสุด 6 เดือนที่แล้ว)
```

**2. สถิติจากฐานข้อมูล 84,922 เคส (Dataset Context)**
```
สถิติผู้ป่วยอายุ 40-50 ปี เพศชาย:
- จำนวนในฐานข้อมูล: 4,231 ราย
- อัตราป่วยมะเร็ง: 23.4%
- ปัจจัยเสี่ยงหลัก: tobacco_use (68%), alcohol (45%)
- อัตราการตรวจพบระยะแรก: 31%
```

**3. Similar Cases**
```
เคสที่คล้ายกัน (อายุใกล้เคียง, ปัจจัยเสี่ยงเหมือนกัน):
- พบ ulcer 2 จาก 10 เคส
- พบ Normal 7 จาก 10 เคส
```

ข้อมูลทั้งหมดนี้ถูกรวมเป็น context string และส่งไปยัง OpenRouter LLM เพื่อสร้างคำแนะนำที่แม่นยำและเฉพาะบุคคลมากขึ้น

---

## 8. OpenRouter LLM Integration

### 8.1 Text Recommendations (`generate_recommendations`)

ใช้ `openai/gpt-4o-mini` สร้างคำแนะนำจาก detection results:

**Input (Prompt Structure):**
```markdown
# Oral Health Screening Analysis Request

## Detection Results
Total detections: 2
Detection #1:
- Class: ulcer
- Confidence: 82.30%
- Location: [120, 200, 80, 60]

## Patient Information
- Age: 45 years
- Gender: Male
- Country: Thailand

## Risk Factors
- Tobacco use
- Alcohol consumption: Moderate

## Statistical Context
[84,922 เคสสถิติ]

## Request
Please provide comprehensive analysis...
```

**Output Format (markdown):**
```
# Summary Assessment
...
## Detailed Findings Analysis
...
## Risk Assessment: HIGH
...
## Immediate Actions
1. Schedule dental specialist within 1 week
...
## Follow-up Recommendations
...
## Preventive Care Advice
...
```

### 8.2 Vision Analysis (`analyze_image_with_vision`)

ใช้ `openai/gpt-4o` วิเคราะห์ภาพโดยตรง:

**Message Structure:**
```json
{
  "model": "openai/gpt-4o",
  "messages": [
    {
      "role": "system",
      "content": "You are an expert oral health specialist AI..."
    },
    {
      "role": "user",
      "content": [
        {
          "type": "image_url",
          "image_url": {
            "url": "data:image/jpeg;base64,/9j/...",
            "detail": "high"
          }
        },
        {
          "type": "text",
          "text": "# Oral Cavity Image Analysis Request\n..."
        }
      ]
    }
  ],
  "temperature": 0.4,
  "max_tokens": 2000
}
```

**System Prompt ของ Vision:**
```
You are an expert oral health specialist AI assistant with advanced
computer vision capabilities. You analyze oral cavity images to detect
and assess potential abnormalities related to oral cancer and lesions.

Your expertise includes identifying:
- Oral squamous cell carcinoma (OSCC)
- Leukoplakia (white patches)
- Erythroplakia (red patches)
- Ulcers and erosions
- Submucosal fibrosis
- Candidiasis
- Normal oral mucosa
...
```

**7 หัวข้อที่ต้องตอบ:**
1. Visual Observations — สิ่งที่เห็นในภาพ
2. Detected Abnormalities — รอยโรคที่น่าสงสัย
3. Risk Assessment — ระดับความเสี่ยง (Low/Moderate/High/Requires Immediate Attention)
4. Clinical Reasoning — เหตุผลการประเมิน
5. Immediate Actions — สิ่งที่ต้องทำทันที
6. Follow-up Recommendations — แผนติดตามผล
7. Preventive Advice — คำแนะนำป้องกัน

---

## 9. Frontend UI (Web Application)

### 9.1 Technology Stack

- **HTML5** — Structure
- **Tailwind CSS** (CDN) — Styling, responsive design
- **Phosphor Icons** — Icon library
- **Three.js** — 3D visualization (landing page)
- **Chart.js** — Analytics charts
- **Google Fonts: Sarabun + Inter** — Thai/English fonts
- **Vanilla JavaScript** — No framework, native WebSocket

### 9.2 UI Flow (Step-by-Step)

**Step 0: Landing Page**
- แสดงสถานะระบบ (Camera: Connected/Disconnected, AI: Ready)
- ปุ่ม UV Sterilization (เปิด/ปิด) พร้อม animation
- ปุ่ม "เริ่มตรวจ" → ไป Step 1

**Step 1: ฟอร์มข้อมูลผู้ป่วย**
- Slider อายุ 1-100 ปี (ค่า default: 35)
- Select เพศ (ชาย/หญิง)
- Toggle พฤติกรรมเสี่ยง:
  - สูบบุหรี่/ยาสูบ (id: `tobacco-check`)
  - ดื่มแอลกอฮอล์ (id: `alcohol-check`)
  - เคี้ยวหมาก (id: `betel-check`)
- ปุ่ม "ถัดไป: ถ่ายภาพช่องปาก"

**Step 2: ถ่ายภาพ 4 มุม**
- Grid 2×2 แสดง slot 4 มุม
- กดที่ slot → เปิด Camera Modal
- Camera Modal แสดง live feed จากกล้อง backend
- ปุ่มถ่ายภาพ (วงกลมสีแดง) → `capture()` บันทึก frame
- ปุ่ม Delete → ลบและถ่ายใหม่
- เมื่อครบ 4 มุม → ปุ่ม "วิเคราะห์" เปิดใช้งาน

**Step 3: Loading / Analyzing**
- แสดง progress animation
- ส่ง 4 ภาพไปยัง `/api/analyze_images` ผ่าน HTTP fetch

**Step 4: ผลลัพธ์**
- Header: ระดับความเสี่ยง (สีแดง/เหลือง/เขียว)
- Grid 4 ภาพพร้อม detection count
- Confidence slider (0-100%) filter detection overlay
- Detection toggle (ON/OFF bounding boxes)
- กดที่ภาพ → เปิด Image Viewer fullscreen
- Panel "รายละเอียดการวิเคราะห์" (โอกาสพบรอยโรค, ความผิดปกติ)
- Panel "คำแนะนำจาก AI"
- **LLM Vision Panel** (สีม่วง-indigo) — ผล GPT-4o Vision
- ปุ่มล่าง: "หน้าแรก" | "วิเคราะห์ด้วย GPT-4o Vision"

### 9.3 Mouse Drag-to-Scroll

ฟีเจอร์ scroll ด้วยการลากเมาส์ เหมือนการปัดนิ้ว:
- `mousedown` → บันทึก startY
- `mousemove` → คำนวณ delta → `scrollTop += delta`
- `mouseup` → หยุด drag
- ป้องกัน accidental click: ถ้า drag > 3px จะ block click event
- Apply อัตโนมัติกับทุก element ที่มี class `.custom-scroll`

### 9.4 Image Viewer Modal

เมื่อกดที่ภาพผลลัพธ์:
- แสดงภาพ fullscreen
- Canvas overlay แสดง bounding boxes
- Severity colors: แดง (critical), ส้ม (high), เหลือง (moderate), ฟ้า (low)
- Slider confidence threshold
- Toggle detection visibility
- รายการ detections ทั้งหมดด้านล่าง
- ปุ่ม navigate ซ้าย/ขวาระหว่าง 4 มุม

### 9.5 Global State Variables

```javascript
// จาก multi_angle.js
window.multiAngleData = {
    capturedImages: [],        // Array[4] of base64 images
    analysisResult: null,      // JSON result จาก backend
    showDetections: true,      // toggle overlay
    confidenceThreshold: 0.5,  // filter threshold
    currentViewerIndex: 0      // active image in viewer
}
window.currentCaptureAngle = 0;  // current camera slot (0-3)

// จาก app.js (class SmartOralStationApp)
window.app = new SmartOralStationApp();
  // .ws           - WebSocket instance
  // .isConnected  - connection state
  // .detections   - latest detection array
  // .serverAddress - backend IP
```

---

## 10. ข้อมูลเชิงเทคนิคที่สำคัญ

### 10.1 Performance Considerations

| Component | เวลาประมวลผลโดยประมาณ |
|-----------|---------------------|
| Image preprocessing (CLAHE + sharpen) | 50-100ms |
| Cloud API YOLO detection | 500-2000ms (depends on network) |
| Local ONNX detection | 200-500ms (Pi 5) |
| GPT-4o Vision analysis | 10-30 seconds |
| GPT-4o-mini recommendations | 5-15 seconds |
| Video frame encoding + send | ~33ms (30fps) |

### 10.2 Image Quality Issues

**ปัญหาที่พบ:** กล้อง USB fixed-focus ถ่ายภาพในปากได้ไม่ชัด
- ภาพพร่ามัว (ขาดการ autofocus สำหรับระยะใกล้)
- แสงน้อยในช่องปาก
- ผลการตรวจอาจเป็น 0 detections จากกล้องจริง

**แนวทางแก้ไข:**
- ใช้ LLM Vision (GPT-4o) วิเคราะห์ภาพแทน YOLO
- CLAHE ช่วยปรับ contrast ในส่วนมืด
- ต้องการกล้องที่มี Macro focus สำหรับระยะใกล้
- เพิ่มแสง UV/LED ภายในอุปกรณ์

### 10.3 Browser Cache Management

**ปัญหา:** Browser cache ทำให้โหลด JavaScript เก่า

**แก้ไขด้วย version query params:**
```html
<script src="/static/app.js?v=20260222-1"></script>
<script src="/static/multi_angle.js?v=20260222-1"></script>
```

HTML ถูก serve พร้อม `Cache-Control: no-cache` header เสมอ

### 10.4 Deployment

**สำหรับ Raspberry Pi 5:**
```bash
# ติดตั้ง dependencies
cd backend
pip install -r requirements.txt
pip install rpi-lgpio  # ต้องใช้สำหรับ Pi 5

# รัน server
python3 main.py
# หรือ
uvicorn main:app --host 0.0.0.0 --port 8000
```

**เข้าถึงผ่าน Browser:**
- Local: `http://localhost:8000`
- Network: `http://[Pi-IP-Address]:8000`

---

## 11. จุดเด่นและความแตกต่างจากระบบอื่น (Unique Value Proposition)

| Feature | Smart Oral Station | Traditional Method |
|---------|-------------------|-------------------|
| ต้องการผู้เชี่ยวชาญ | ไม่ต้อง (เจ้าหน้าที่ทั่วไปใช้ได้) | ทันตแพทย์เฉพาะทาง |
| เวลาตรวจ | < 5 นาที | 30-60 นาที |
| ราคาต่อครั้ง | ~50 บาท (ประมาณการ) | 500-2,000 บาท |
| ความสามารถ AI | YOLO + GPT-4o Vision + RAG | ไม่มี |
| บันทึกประวัติ | SQLite database | กระดาษ/manual |
| คำแนะนำ | เฉพาะบุคคล (personalized) | standard protocol |
| Portability | Raspberry Pi 5 (compact) | เครื่องมือขนาดใหญ่ |
| UV Sterilization | มีในตัว | แยกต่างหาก |

---

## 12. จริยธรรมและความปลอดภัย (Ethics & Safety)

### ข้อจำกัดที่ระบบยึดถือ

1. **เป็นเพียงเครื่องมือคัดกรอง ไม่ใช่การวินิจฉัย**
   - ทุกผลต้องได้รับการยืนยันโดยทันตแพทย์
   - ระบบระบุชัดเจนใน UI และในคำแนะนำ

2. **ความเป็นส่วนตัวของข้อมูล**
   - ข้อมูลเก็บใน local SQLite ไม่ส่งออกภายนอก
   - ภาพไม่ถูกบันทึกถาวรโดย default
   - ใช้ HTTPS/local network

3. **ความโปร่งใสของ AI**
   - แสดง Confidence Score ทุกการตรวจ
   - แสดงโมเดลที่ใช้ (model_used field)
   - มี fallback recommendations เมื่อ API ล้มเหลว

4. **Bias Considerations**
   - Dataset 84,922 เคสครอบคลุมหลายประเทศ
   - รองรับ Thai population (เพิ่ม context ใน prompt)
   - ระบุ limitation ของโมเดล (trained data bias)

---

## 13. แผนพัฒนาต่อ (Roadmap)

### ระยะที่ 1 (ปัจจุบัน — Prototype)
- ✅ Backend FastAPI + WebSocket
- ✅ YOLO Object Detection (Cloud API + Local ONNX)
- ✅ GPT-4o Vision Analysis
- ✅ RAG-enhanced recommendations
- ✅ Hardware control (UV sterilization)
- ✅ Web UI (responsive, touchscreen-optimized)
- ✅ 7-class detection model
- ✅ SQLite database

### ระยะที่ 2 (6 เดือน — Clinical Testing)
- Clinical Trial กับ รพ.สต. นำร่อง 3 แห่ง
- เก็บ real-world dataset (ภาพจากผู้ป่วยจริง)
- Fine-tune YOLO model ด้วยข้อมูลคนไทย
- เพิ่ม Macro lens + LED ring light
- พัฒนา Flutter app สำหรับ tablet

### ระยะที่ 3 (1-2 ปี — Commercialization)
- ขอ Medical Device Certification (อย.)
- Pilot program: 100 รพ.สต. ในจังหวัดนำร่อง
- API integration กับระบบ HIS (Hospital Information System)
- Multi-language support (ภาษาไทย, English, เขมร)

### ระยะที่ 4 (3-5 ปี — Scale)
- ขยาย 11,000 รพ.สต. ทั่วประเทศ
- Export ไปอาเซียน (Myanmar, Cambodia, Vietnam)
- เพิ่มการตรวจโรคช่องปากอื่น (ฟันผุ, เหงือกอักเสบ)
- Integration กับ National Health Data System

---

## 14. สรุปตัวเลขสำคัญ

| หัวข้อ | ตัวเลข |
|-------|-------|
| Dataset ที่ใช้ฝึก | 84,922 เคส |
| ประเภทรอยโรคที่ตรวจจับ | 7 ประเภท |
| มุมถ่ายภาพ | 4 มุม (หน้า, ซ้าย, ขวา, เพดาน) |
| Confidence threshold | 0.25 (YOLO) |
| เวลาตรวจทั้งหมด | < 5 นาที |
| FPS Video Streaming | ~30 FPS |
| LLM Response time | 10-30 วินาที |
| Camera Resolution | 1280×720 px |
| YOLO Input Size | 640×640 px |
| รพ.สต. ในไทย (target market) | 11,000+ แห่ง |
| อัตรารอดชีวิต Stage I | 80% |
| อัตรารอดชีวิต Stage III-IV | < 50% |

---

*เอกสารนี้จัดทำสำหรับใช้กับ NotebookLM เพื่อการวิเคราะห์และสร้างเนื้อหาการนำเสนอ Smart Oral Station*
*อัปเดตล่าสุด: กุมภาพันธ์ 2569*
