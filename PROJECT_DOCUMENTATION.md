# 📋 Smart Oral Station — เอกสารอธิบายโปรเจคฉบับสมบูรณ์

> **ระบบคัดกรองมะเร็งช่องปากอัจฉริยะ ด้วย AI บน Raspberry Pi 5**
> เวอร์ชัน: 1.0 | อัปเดตล่าสุด: เมษายน 2026

---

## สารบัญ

1. [ภาพรวมโปรเจค](#1-ภาพรวมโปรเจค)
2. [สถาปัตยกรรมระบบ](#2-สถาปัตยกรรมระบบ)
3. [โครงสร้างโฟลเดอร์](#3-โครงสร้างโฟลเดอร์)
4. [Backend — รายละเอียดทุกไฟล์](#4-backend--รายละเอียดทุกไฟล์)
5. [Frontend — Web App](#5-frontend--web-app)
6. [Frontend — Flutter App](#6-frontend--flutter-app)
7. [Frontend — Kivy App](#7-frontend--kivy-app)
8. [AI / ML Pipeline](#8-ai--ml-pipeline)
9. [โมเดล YOLO — รายละเอียด](#9-โมเดล-yolo--รายละเอียด)
10. [Image Quality Bridge](#10-image-quality-bridge)
11. [ฐานข้อมูล](#11-ฐานข้อมูล)
12. [RAG Service](#12-rag-service)
13. [LLM Integration (OpenRouter)](#13-llm-integration-openrouter)
14. [Hardware — GPIO & อุปกรณ์](#14-hardware--gpio--อุปกรณ์)
15. [WebSocket Protocol](#15-websocket-protocol)
16. [REST API Endpoints](#16-rest-api-endpoints)
17. [การติดตั้งและรัน](#17-การติดตั้งและรัน)
18. [ความเข้ากันได้ข้ามแพลตฟอร์ม](#18-ความเข้ากันได้ข้ามแพลตฟอร์ม)
19. [Testing](#19-testing)
20. [ข้อจำกัดและแผนพัฒนา](#20-ข้อจำกัดและแผนพัฒนา)

---

## 1. ภาพรวมโปรเจค

### 1.1 ปัญหาที่แก้ไข

มะเร็งช่องปากเป็นมะเร็งอันดับ 6 ที่พบบ่อยในเอเชียตะวันออกเฉียงใต้ กว่า 60% ของผู้ป่วยมาพบแพทย์ในระยะลุกลาม เพราะขาดการคัดกรองเชิงรุก โดยเฉพาะในพื้นที่ห่างไกลที่ไม่มีทันตแพทย์เฉพาะทาง

### 1.2 Solution

**Smart Oral Station** เป็นอุปกรณ์คัดกรองมะเร็งช่องปากแบบ AI-Powered ที่:

- ใช้ **กล้อง Intraoral** ถ่ายภาพช่องปาก 4 มุม (หน้า, แก้มซ้าย, แก้มขวา, เพดาน/ลิ้น)
- **YOLO Object Detection** ตรวจจับรอยโรค 7 ประเภท
- **RAG (Retrieval-Augmented Generation)** ดึงข้อมูลจากฐานข้อมูล 84,922 เคส
- **LLM (GPT-4o via OpenRouter)** สร้างคำแนะนำทางการแพทย์เฉพาะบุคคล
- ทำงานบน **Raspberry Pi 5** (8GB RAM) แบบ standalone
- มี **UV-C sterilization** ฆ่าเชื้อโรคอัตโนมัติ

### 1.3 เทคโนโลยีหลัก

| ส่วน | เทคโนโลยี |
|------|----------|
| Hardware | Raspberry Pi 5 (8GB), USB Intraoral Camera (1280×720), UV-C LED, Servo Motors |
| Backend | Python 3.11, FastAPI, Uvicorn, WebSocket |
| AI Detection | YOLOv8 (Ultralytics .pt / TFLite / ONNX via OpenCV DNN) |
| AI Recommendations | OpenRouter API → GPT-4o Vision + GPT-4o-mini |
| RAG | Custom RAG service + Kaggle dataset (84,922 cases) |
| Database | SQLite |
| Web Frontend | HTML5, Tailwind CSS, Vanilla JavaScript |
| Mobile Frontend | Flutter (Dart), Kivy (Python) |
| Image Processing | OpenCV, Pillow, NumPy |

### 1.4 สถิติโค้ด

| ส่วน | จำนวนบรรทัด | จำนวนไฟล์ |
|------|------------|----------|
| Backend (Python) | ~8,050 | 17 ไฟล์ (.py) |
| Web App (JS/HTML/CSS) | ~4,940 | 4 ไฟล์ |
| Flutter App (Dart) | ~4,230 | 14 ไฟล์ |
| Kivy App (Python) | ~1,030 | 8 ไฟล์ |
| **รวม** | **~18,250** | **43 ไฟล์** |

---

## 2. สถาปัตยกรรมระบบ

### 2.1 Architecture Overview

```
┌──────────────────────────────────────────────────────────┐
│                    FRONTEND (เลือก 1)                     │
│  ┌──────────┐  ┌──────────────┐  ┌────────────────────┐  │
│  │ Web App  │  │ Flutter App  │  │   Kivy App (Pi)    │  │
│  │ (Browser)│  │(Android/iOS) │  │  (Touchscreen)     │  │
│  └────┬─────┘  └──────┬───────┘  └─────────┬──────────┘  │
│       │               │                    │              │
│       └───────────────┴────────────────────┘              │
│                       │ WebSocket / REST                  │
├───────────────────────┼──────────────────────────────────┤
│                 BACKEND (FastAPI)                         │
│  ┌─────────────────────────────────────────────────────┐ │
│  │                    main.py                          │ │
│  │  ┌──────────┐ ┌───────────┐ ┌────────────────────┐ │ │
│  │  │ Camera   │ │ Hardware  │ │  AIInferenceHandler │ │ │
│  │  │ Handler  │ │ Controller│ │                     │ │ │
│  │  │ (OpenCV) │ │  (GPIO)   │ │  ┌───────────────┐ │ │ │
│  │  └──────────┘ └───────────┘ │  │   Detector    │ │ │ │
│  │                             │  │ (YOLO/TFLite) │ │ │ │
│  │                             │  └───────┬───────┘ │ │ │
│  │                             │          │         │ │ │
│  │                             │  ┌───────▼───────┐ │ │ │
│  │                             │  │ Quality Bridge│ │ │ │
│  │                             │  │ (Enhancement) │ │ │ │
│  │                             │  └───────┬───────┘ │ │ │
│  │                             │          │         │ │ │
│  │  ┌──────────┐ ┌───────────┐│  ┌───────▼───────┐ │ │ │
│  │  │ Database │ │    RAG    ││  │   OpenRouter  │ │ │ │
│  │  │ (SQLite) │ │  Service  ││  │  (GPT-4o LLM) │ │ │ │
│  │  └──────────┘ └───────────┘│  └───────────────┘ │ │ │
│  │                            └────────────────────┘ │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

### 2.2 Data Flow — ขั้นตอนการคัดกรอง

```
1. ผู้ใช้กดปุ่ม "เริ่มคัดกรอง"
   │
2. ระบบเปิดกล้อง → Stream ภาพ realtime ผ่าน WebSocket
   │
3. ผู้ใช้ถ่ายภาพ 4 มุม (Front, Left Cheek, Right Cheek, Palate/Tongue)
   │
4. ส่งภาพ 4 ภาพ (Base64) ไป Backend
   │
5. Image Quality Bridge ประเมิน + ปรับปรุงคุณภาพภาพ
   │   ├── assess_image_quality() → คะแนนคุณภาพ 0-100
   │   └── enhance_for_detection() → เลือก strategy (minimal/moderate/aggressive/extreme)
   │
6. YOLO Detection → ตรวจจับรอยโรคจากภาพ 4 มุม
   │   ├── detect_multi_angle([img1, img2, img3, img4])
   │   └── ผลลัพธ์: bounding boxes + class + confidence + severity
   │
7. RAG Service ดึงข้อมูลเคสคล้าย + บริบทจาก dataset 84,922 เคส
   │
8. OpenRouter LLM (GPT-4o) สร้างคำแนะนำ
   │   ├── วิเคราะห์ผลตรวจ + Risk factors + ข้อมูล RAG
   │   └── สร้างรายงานภาษาไทย + คำแนะนำเฉพาะบุคคล
   │
9. ส่งผลลัพธ์กลับ Frontend → แสดงรายงาน + บันทึกลง Database
```

---

## 3. โครงสร้างโฟลเดอร์

```
smart_oral_station/
│
├── backend/                        # 🐍 Python Backend (FastAPI)
│   ├── main.py                     #    Main server (1,487 บรรทัด)
│   ├── tflite_detector.py          #    YOLO detectors ทั้งหมด (1,980 บรรทัด)
│   ├── ai_detector.py              #    ONNX detector แบบแยก (558 บรรทัด)
│   ├── image_quality_bridge.py     #    แก้ domain gap ภาพ (933 บรรทัด)
│   ├── image_preprocessor.py       #    Basic image preprocessing (347 บรรทัด)
│   ├── advanced_enhancer.py        #    Aggressive enhancement (267 บรรทัด)
│   ├── database.py                 #    SQLite ORM (501 บรรทัด)
│   ├── rag_service.py              #    RAG context builder (365 บรรทัด)
│   ├── openrouter_service.py       #    LLM API integration (543 บรรทัด)
│   ├── requirements.txt            #    Python dependencies
│   ├── start_backend.sh            #    Script เริ่ม server
│   ├── models/                     #    โมเดล AI
│   │   ├── best.pt                 #       Ultralytics YOLO (42 MB)
│   │   ├── best.onnx               #       ONNX format (5 MB)
│   │   ├── best.tflite             #       TFLite format (5 MB)
│   │   └── README.md
│   └── test_*.py                   #    Test scripts (7 ไฟล์)
│
├── web_app/                        # 🌐 Web Frontend
│   ├── index.html                  #    Main HTML (1,935 บรรทัด)
│   ├── app.js                      #    Main JavaScript (802 บรรทัด)
│   ├── multi_angle.js              #    Multi-angle capture logic (860 บรรทัด)
│   └── styles.css                  #    Tailwind + Custom CSS (1,341 บรรทัด)
│
├── flutter_app/                    # 📱 Flutter Mobile App
│   ├── lib/
│   │   ├── main.dart               #    Entry point
│   │   ├── models/                 #    Data models (4 ไฟล์)
│   │   ├── providers/              #    State management
│   │   ├── screens/                #    UI screens (5 ไฟล์)
│   │   ├── services/               #    WebSocket service
│   │   ├── utils/                  #    Theme utilities
│   │   └── widgets/                #    Reusable widgets
│   └── pubspec.yaml                #    Dart dependencies
│
├── kivy_app/                       # 🖥️ Kivy Desktop/Pi App
│   ├── main.py                     #    Entry point
│   ├── config.py                   #    Configuration
│   ├── screens/                    #    UI screens (3 screens)
│   └── services/                   #    WebSocket service
│
├── *.md                            # 📄 Documentation (18 ไฟล์)
├── *.sh                            # 🔧 Shell scripts (8 ไฟล์)
├── .gitignore                      # Git ignore rules
└── *.pdf                           # 📋 Hackathon documents
```

---

## 4. Backend — รายละเอียดทุกไฟล์

### 4.1 `main.py` — Main Server (1,487 บรรทัด)

ไฟล์หลักที่เป็นหัวใจของระบบ ทำหน้าที่:

**Classes:**

| Class | หน้าที่ |
|-------|--------|
| `HardwareController` | ควบคุม GPIO (UV-C LED, Servo Motors, Linear Actuator) |
| `CameraHandler` | จัดการ USB Camera (find, start, capture, stream) |
| `AIInferenceHandler` | ประสานงาน AI pipeline (Detector + RAG + LLM) |

**API Endpoints:**

| Method | Path | หน้าที่ |
|--------|------|--------|
| GET | `/` | Serve Web App (index.html) |
| GET | `/api/status` | สถานะระบบ (hardware, camera, model, dataset) |
| POST | `/api/hardware/home` | สั่ง Hardware กลับตำแหน่ง home |
| POST | `/api/analyze_images` | วิเคราะห์ภาพ 4 มุม (REST) |
| POST | `/api/analyze_with_llm` | ส่งผลตรวจไป LLM เพื่อสร้างคำแนะนำ |
| GET | `/results/{reference_id}` | ดึงผลตรวจเก่า |
| WS | `/ws` | WebSocket real-time communication |

**WebSocket Commands:**

| Command | หน้าที่ |
|---------|--------|
| `START_CAMERA` | เริ่มกล้อง + stream ภาพ |
| `STOP_CAMERA` | หยุดกล้อง |
| `CAPTURE_IMAGE` | ถ่ายภาพ 1 ภาพ |
| `ANALYZE_MULTI_ANGLE` | วิเคราะห์ภาพ 4 มุมพร้อมกัน |
| `SET_UV` | เปิด/ปิด UV-C sterilization |
| `SET_SERVO` | ควบคุม Servo motor |
| `SAVE_PATIENT` | บันทึกข้อมูลผู้ป่วย |
| `GET_LLM_RECOMMENDATIONS` | ขอคำแนะนำจาก AI |

**Config Flags:**

```python
USE_QUALITY_BRIDGE = True   # เปิด/ปิด Image Quality Bridge
USE_PREPROCESSING = True    # เปิด/ปิด basic preprocessing
HAS_QUALITY_BRIDGE = True   # มีไฟล์ image_quality_bridge.py หรือไม่
GPIO_AVAILABLE = True/False # มี RPi.GPIO หรือไม่ (False บน Mac)
```

---

### 4.2 `tflite_detector.py` — YOLO Detectors (1,980 บรรทัด)

ไฟล์ที่มี **Detector classes ทั้งหมด** ของระบบ:

#### Classes:

| Class | Format | ข้อดี | ข้อเสีย |
|-------|--------|------|--------|
| `UltralyticsDetector` | .pt (PyTorch) | แม่นยำสุด, ใช้ GPU ได้ | ต้องลง PyTorch (~2GB) |
| `CloudAPIDetector` | Cloud API | ไม่ต้องลงอะไร | ต้องมี Internet |
| `TFLiteDetector` | .tflite | เบา, เร็วบน Pi | แม่นยำน้อยกว่า |
| `OpenCVDNNDetector` | .onnx | ไม่ต้อง PyTorch | ช้ากว่า .pt |
| `MockDetector` | (จำลอง) | ทดสอบได้ทุกที่ | ไม่ใช่ผลจริง |

#### Factory Function: `get_detector()`

```python
def get_detector(model_path="models/best.pt", conf_threshold=0.25, use_cloud_api=False):
    """
    ลำดับความสำคัญ:
    1. Ultralytics .pt    (ถ้ามี ultralytics + best.pt)
    2. Cloud API          (ถ้า use_cloud_api=True)
    3. TFLite             (ถ้ามี tflite-runtime + best.tflite)
    4. OpenCV DNN ONNX    (ถ้ามี best.onnx)
    5. Mock               (fallback สุดท้าย)
    """
```

#### Detection Output Format:

ทุก detector ส่งผลลัพธ์ในรูปแบบเดียวกัน:

```python
# detect(image) → List[Dict]
{
    'bbox': [x1, y1, x2, y2],     # พิกัดกรอบ (pixels)
    'score': 0.87,                  # ความมั่นใจ (0.0-1.0)
    'class_id': 1,                  # index ของ class
    'class_name': 'cancer_inner',   # ชื่อ class
    'class': 'cancer_inner',        # alias
    'severity': 5,                  # ระดับความรุนแรง (0-5)
    'priority': 'CRITICAL',         # CRITICAL/HIGH/MODERATE/LOW/NORMAL
    'color': (0, 0, 255),           # สีสำหรับวาดกรอบ (BGR)
    'description': 'มะเร็งช่องปาก...' # คำอธิบายภาษาไทย
}

# detect_multi_angle(images) → Dict
{
    'detected': True,
    'total_detections': 5,
    'angle_results': [
        {'angle': 'Front', 'angle_index': 0, 'detections': [...], 'detection_count': 2},
        {'angle': 'Left Cheek', ...},
        {'angle': 'Right Cheek', ...},
        {'angle': 'Palate/Tongue', ...}
    ],
    'severity_stats': {
        'critical_count': 1, 'high_count': 0, 'moderate_count': 2,
        'low_count': 1, 'normal_count': 1, 'class_distribution': {...}
    },
    'risk_assessment': {
        'risk_level': 'High',
        'risk_score': 88,
        'recommendation': '⚠️ พบความผิดปกติร้ายแรง...'
    }
}
```

#### Shared Constants (ทุก class ใช้ร่วมกัน):

```python
CLASS_NAMES = [
    "Normal",          # 0 — ปกติ
    "cancer_inner",    # 1 — มะเร็งช่องปากด้านใน
    "cancer_outer",    # 2 — มะเร็งช่องปากด้านนอก
    "herpes_inner",    # 3 — เริมในช่องปาก
    "herpes_outer",    # 4 — เริมริมฝีปาก
    "injury",          # 5 — บาดแผล/การบาดเจ็บ
    "ulcer"            # 6 — แผลในปาก
]

SEVERITY_LEVELS = {
    "cancer_inner":  {"level": 5, "priority": "CRITICAL"},
    "cancer_outer":  {"level": 5, "priority": "CRITICAL"},
    "ulcer":         {"level": 3, "priority": "HIGH"},
    "herpes_inner":  {"level": 2, "priority": "MODERATE"},
    "herpes_outer":  {"level": 2, "priority": "MODERATE"},
    "injury":        {"level": 1, "priority": "LOW"},
    "Normal":        {"level": 0, "priority": "NORMAL"}
}
```

> ⚠️ **หมายเหตุสำคัญ:** ลำดับ CLASS_NAMES ต้องตรงกับ Roboflow training dataset index เท่านั้น ถ้าสลับ → โมเดลบอก "Normal" แต่ระบบแปลเป็น "cancer" ได้!

---

### 4.3 `ai_detector.py` — ONNX Detector แบบแยก (558 บรรทัด)

Detector แยกอิสระจาก tflite_detector.py ใช้ ONNX Runtime หรือ OpenCV DNN:

```python
class OralLesionDetector:
    # ใช้ CLASS_NAMES เป็น dict {0: "Normal", 1: "cancer_inner", ...}
    # รองรับ: onnxruntime (ถ้าลงได้) หรือ OpenCV DNN (fallback)
    # Methods: detect(), detect_multi_angle(), draw_detections()
```

---

### 4.4 `image_quality_bridge.py` — แก้ Domain Gap (933 บรรทัด)

**ปัญหา:** ภาพจากกล้อง USB คุณภาพต่ำ (เบลอ, มืด, สีผิดเพี้ยน) แต่โมเดลถูก train ด้วยภาพคุณภาพสูงจาก Internet → detection ไม่เจอ

**วิธีแก้:** Image Quality Bridge ประเมินคุณภาพภาพแล้วเลือก enhancement strategy อัตโนมัติ

#### ขั้นตอน:

```
1. assess_image_quality(image) → ImageQualityReport
   ├── blur_score      (0-1, ยิ่งสูงยิ่งเบลอ)
   ├── brightness       (0-255)
   ├── contrast          (ส่วนเบี่ยงเบนมาตรฐาน)
   ├── saturation        (ค่าเฉลี่ย)
   ├── quality_score     (0-100, คะแนนรวม)
   └── recommended_strategy ("minimal"/"moderate"/"aggressive"/"extreme")

2. enhance_for_detection(image, strategy="auto") → enhanced_image
   ├── minimal:    CLAHE อ่อนๆ + sharpen เล็กน้อย (คะแนน ≥70)
   ├── moderate:   CLAHE + white balance + sharpen + color boost (คะแนน 40-70)
   ├── aggressive: dehaze + gamma + multi-scale sharpen + tissue color boost (คะแนน 20-40)
   └── extreme:    ทุกอย่าง + contrast stretch + super sharpen (คะแนน <20)

3. bridge_and_detect(image, detector) → detections
   ├── TTA (Test-Time Augmentation): สร้างภาพหลาย variant
   ├── รันโมเดลหลายรอบ
   └── merge_detections(): รวมผลจากทุก variant (weighted voting)
```

#### Functions หลัก:

| Function | หน้าที่ |
|----------|--------|
| `assess_image_quality()` | ประเมินคุณภาพภาพ |
| `enhance_for_detection()` | ปรับปรุงภาพ 4 ระดับ |
| `generate_detection_variants()` | สร้าง TTA variants |
| `merge_detections()` | รวมผล multi-pass (NMS + weighted) |
| `bridge_and_detect()` | ครบวงจร: ประเมิน → ปรับ → detect → merge |
| `bridge_and_detect_multi_angle()` | เวอร์ชัน 4 มุม |
| `get_adaptive_threshold()` | ปรับ threshold ตามคุณภาพ |

---

### 4.5 `image_preprocessor.py` — Basic Preprocessing (347 บรรทัด)

Preprocessing แบบง่ายสำหรับปรับภาพก่อน detect:

```python
class ImagePreprocessor:
    # Pipeline: resize → denoise → enhance_contrast (CLAHE) → sharpen → color_correct
    # ใช้เป็น fallback เมื่อไม่มี Quality Bridge
```

---

### 4.6 `advanced_enhancer.py` — Aggressive Enhancement (267 บรรทัด)

สำหรับภาพที่เบลอมาก:

```python
# Functions:
# - enhance_blurred_image(): หลายเทคนิครวมกัน
# - deblur_wiener(): Wiener deconvolution
# - enhance_details(): เน้นรายละเอียด
# - adaptive_contrast(): ปรับ contrast แบบ adaptive
```

---

### 4.7 `database.py` — SQLite Database (501 บรรทัด)

```python
class Database:
    # Tables: patients, risk_factors, screening_results, ai_predictions, dataset_records
    # Methods:
    #   create_patient(), get_patient(), update_patient()
    #   save_risk_factors(), get_risk_factors()
    #   save_screening_result(), get_screening_result(), get_patient_screenings()
    #   import_kaggle_dataset(), get_dataset_stats()
```

---

### 4.8 `rag_service.py` — RAG Service (365 บรรทัด)

```python
class RAGService:
    # ดึงข้อมูลจาก database เพื่อสร้าง context ให้ LLM
    # Methods:
    #   get_patient_context()         → ข้อมูลผู้ป่วย
    #   get_dataset_context()         → สถิติจาก dataset
    #   get_similar_cases()           → เคสที่คล้ายกัน
    #   get_risk_assessment_context() → ปัจจัยเสี่ยง
    #   build_comprehensive_context() → รวมทุกอย่างเข้าด้วยกัน
```

---

### 4.9 `openrouter_service.py` — LLM Integration (543 บรรทัด)

```python
class OpenRouterService:
    # เชื่อมกับ OpenRouter API เพื่อใช้ GPT-4o
    # Methods:
    #   generate_recommendations() → คำแนะนำจากผลตรวจ + RAG context
    #   analyze_image_with_vision() → GPT-4o Vision วิเคราะห์ภาพโดยตรง
    #   test_connection()           → ทดสอบ API key
    #
    # Models ที่ใช้:
    #   - openai/gpt-4o          (Vision analysis)
    #   - openai/gpt-4o-mini     (Text recommendations)
```

---

## 5. Frontend — Web App

### 5.1 โครงสร้าง

| ไฟล์ | บรรทัด | หน้าที่ |
|------|--------|--------|
| `index.html` | 1,935 | Layout หลัก + Tailwind CSS + inline scripts สำหรับ multi-angle |
| `app.js` | 802 | SmartOralStation class — จัดการ WebSocket, camera, UI states |
| `multi_angle.js` | 860 | MultiAngleCapture class — ถ่ายภาพ 4 มุม + ส่งวิเคราะห์ |
| `styles.css` | 1,341 | Custom styles + animations + fullscreen mode |

### 5.2 UI Screens

```
1. Welcome Screen        → กรอกข้อมูลผู้ป่วย + Risk factors
2. Camera/Scanning       → ดูภาพ realtime + ถ่ายภาพ 4 มุม
3. Multi-Angle Capture   → Guide ทีละมุม (Front → Left → Right → Palate)
4. Analysis Loading      → Analyzing... animation
5. Results Screen        → ผลตรวจ + severity + AI recommendations
6. Full Report           → รายละเอียดทุกมุม + bounding boxes + LLM report
```

### 5.3 WebSocket Connection

```javascript
// app.js
class SmartOralStation {
    connectWebSocket() {
        this.ws = new WebSocket(`ws://${host}/ws`);
        // ส่ง/รับ JSON messages
        // รับ camera frames เป็น base64
        // รับ detection results
    }
}
```

---

## 6. Frontend — Flutter App

### 6.1 โครงสร้าง (14 ไฟล์, ~4,230 บรรทัด)

```
flutter_app/lib/
├── main.dart                              # Entry + MaterialApp
├── models/
│   ├── ai_detection_result.dart           # Detection result model
│   ├── multi_angle_result.dart            # Multi-angle result model
│   ├── scan_state.dart                    # Scan state enum
│   └── system_status.dart                 # System status model
├── providers/
│   └── app_state_provider.dart            # ChangeNotifier state management
├── screens/
│   ├── welcome_screen.dart                # หน้าต้อนรับ + ข้อมูลผู้ป่วย
│   ├── scanning_screen.dart               # หน้ากล้อง + ถ่ายภาพ
│   ├── multi_angle_capture_screen.dart    # ถ่ายภาพ 4 มุม
│   ├── multi_angle_result_screen.dart     # ผลตรวจ 4 มุม
│   └── result_screen.dart                 # หน้าผลตรวจรวม
├── services/
│   └── websocket_service.dart             # WebSocket client
├── utils/
│   └── app_theme.dart                     # Theme + Colors
└── widgets/
    └── detection_image_viewer.dart         # แสดงภาพ + bounding boxes
```

---

## 7. Frontend — Kivy App

### 7.1 โครงสร้าง (8 ไฟล์, ~1,030 บรรทัด)

```
kivy_app/
├── main.py                    # Entry point + ScreenManager
├── config.py                  # Server URL, camera settings
├── screens/
│   ├── welcome_screen.py      # หน้าต้อนรับ
│   ├── scanning_screen.py     # หน้ากล้อง
│   └── result_screen.py       # หน้าผลตรวจ
└── services/
    └── websocket_service.py   # WebSocket client
```

> สำหรับใช้กับ Touchscreen บน Raspberry Pi โดยตรง ไม่ต้องผ่าน Browser

---

## 8. AI / ML Pipeline

### 8.1 ขั้นตอนการทำงาน

```
Input: ภาพ BGR (1280×720) จากกล้อง USB
  │
  ▼
┌─────────────────────────────────────┐
│  1. Image Quality Assessment        │
│     blur_score, brightness,         │
│     contrast, saturation            │
│     → quality_score (0-100)         │
│     → strategy recommendation       │
└──────────────┬──────────────────────┘
               │
  ▼            │
┌─────────────────────────────────────┐
│  2. Adaptive Enhancement            │
│     minimal / moderate /            │
│     aggressive / extreme            │
│     → enhanced image                │
└──────────────┬──────────────────────┘
               │
  ▼            │
┌─────────────────────────────────────┐
│  3. YOLO Detection                  │
│     Input: 640×640 (resized)        │
│     Model: YOLOv8 (7 classes)       │
│     Output: boxes + classes + conf  │
│     NMS: IoU threshold = 0.45       │
│     Conf threshold: 0.25           │
└──────────────┬──────────────────────┘
               │
  ▼            │
┌─────────────────────────────────────┐
│  4. Multi-Angle Aggregation         │
│     รวมผลจาก 4 มุม                    │
│     → severity stats                │
│     → risk assessment               │
└──────────────┬──────────────────────┘
               │
  ▼            │
┌─────────────────────────────────────┐
│  5. RAG Context Building            │
│     - ข้อมูลผู้ป่วย                     │
│     - เคสที่คล้ายจาก dataset           │
│     - สถิติทางการแพทย์                  │
└──────────────┬──────────────────────┘
               │
  ▼            │
┌─────────────────────────────────────┐
│  6. LLM Recommendations            │
│     GPT-4o + RAG context            │
│     → คำแนะนำเฉพาะบุคคล               │
│     → ระดับความเสี่ยง                   │
│     → ควรพบแพทย์หรือไม่                 │
└─────────────────────────────────────┘
```

### 8.2 Confidence & Risk Levels

| Risk Level | เงื่อนไข | Risk Score | คำแนะนำ |
|-----------|---------|-----------|---------|
| **High** | พบ cancer หรือ severity ≥ 5 | 85-100 | ⚠️ กรุณาพบแพทย์ทันที |
| **Medium** | พบ ulcer หรือ severity ≥ 3 | 50-80 | แนะนำให้พบแพทย์ |
| **Low** | พบ herpes/injury | 10-30 | สังเกตอาการต่อไป |
| **Normal** | ไม่พบความผิดปกติ | 0 | สุขภาพช่องปากดี |

---

## 9. โมเดล YOLO — รายละเอียด

### 9.1 Training Data (Roboflow)

| Class | Index | Annotations | Images | ความรุนแรง |
|-------|-------|------------|--------|-----------|
| Normal | 0 | 779 | 779 | ปกติ |
| cancer_inner | 1 | 3,059 | 1,212 | วิกฤต |
| cancer_outer | 2 | 166 | 97 | วิกฤต |
| herpes_inner | 3 | 76 | 64 | ปานกลาง |
| herpes_outer | 4 | 243 | 234 | ปานกลาง |
| injury | 5 | 193 | 191 | ต่ำ |
| ulcer | 6 | 318 | 288 | สูง |
| **รวม** | | **4,834** | **2,865** | |

### 9.2 Model Formats

| Format | ไฟล์ | ขนาด | ใช้กับ | Library |
|--------|------|------|--------|---------|
| **PyTorch (.pt)** | `best.pt` | 42 MB | Mac, PC (GPU/CPU) | `ultralytics` |
| **ONNX (.onnx)** | `best.onnx` | 5 MB | ทุกแพลตฟอร์ม | `opencv-python` (DNN) |
| **TFLite (.tflite)** | `best.tflite` | 5 MB | Raspberry Pi, Mobile | `tflite-runtime` |

### 9.3 Model Input/Output

```
Input:  [1, 640, 640, 3]  float32  (BGR image normalized to 0-1)
Output: ขึ้นกับ format:
  - .pt:     Ultralytics Results object → boxes.xyxy, boxes.conf, boxes.cls
  - .onnx:   [1, 11, 8400] → transpose → [8400, 11] (4 box + 7 class scores)
  - .tflite: [1, 300, 6] → end2end format (x1, y1, x2, y2, score, class_id)
```

---

## 10. Image Quality Bridge

### 10.1 ทำไมต้องมี?

| | ภาพ Training (จาก Internet) | ภาพจากกล้อง USB |
|--|---------------------------|----------------|
| ความละเอียด | สูง (มักเป็นกล้องทางการแพทย์) | ต่ำ-กลาง (USB 720p) |
| แสง | ดี, สม่ำเสมอ | ไม่สม่ำเสมอ, มีแสงจากไฟ LED |
| โฟกัส | คมชัด | เบลอบ่อย (โฟกัสไม่ทัน) |
| สี | สมจริง | อาจผิดเพี้ยน (white balance ไม่ดี) |

**→ Domain Gap ทำให้โมเดลที่แม่นบน training set กลับ detect ไม่เจอกับภาพจริง**

### 10.2 Enhancement Strategies

| Strategy | Quality Score | ทำอะไร |
|----------|-------------|--------|
| `minimal` | ≥ 70 | CLAHE อ่อนๆ + unsharp mask |
| `moderate` | 40-69 | CLAHE + white balance + sharpen + color boost |
| `aggressive` | 20-39 | dehaze + gamma correction + multi-scale sharpen + tissue color boost |
| `extreme` | < 20 | ทุกอย่างข้างต้น + contrast stretch + super sharpening |

### 10.3 Multi-Pass Detection (TTA)

```
ภาพต้นฉบับ → สร้าง variants:
  ├── original (enhanced)
  ├── color-focused variant (เน้นสี tissue)
  ├── contrast-focused variant (เน้น contrast)
  └── (optional: flipped, rotated)

รัน detect() ทุก variant → รวมผลด้วย merge_detections()
  ├── Group overlapping boxes (IoU > threshold)
  ├── Weighted average position & confidence
  └── เก็บเฉพาะ detections ที่ผ่าน adaptive threshold
```

---

## 11. ฐานข้อมูล

### 11.1 Schema

```sql
-- ผู้ป่วย
CREATE TABLE patients (
    id TEXT PRIMARY KEY,           -- UUID
    name TEXT, age INTEGER, gender TEXT,
    phone TEXT, address TEXT,
    created_at TIMESTAMP, updated_at TIMESTAMP
);

-- ปัจจัยเสี่ยง
CREATE TABLE risk_factors (
    id INTEGER PRIMARY KEY,
    patient_id TEXT REFERENCES patients(id),
    smoking BOOLEAN, alcohol BOOLEAN,
    betel_nut BOOLEAN,             -- หมากพลู
    family_history BOOLEAN,
    dental_problems TEXT,
    other_conditions TEXT,
    created_at TIMESTAMP
);

-- ผลการคัดกรอง
CREATE TABLE screening_results (
    id INTEGER PRIMARY KEY,
    reference_id TEXT UNIQUE,       -- รหัสอ้างอิง
    patient_id TEXT,
    detection_results TEXT,         -- JSON ผลตรวจ
    risk_level TEXT,                -- High/Medium/Low
    risk_score REAL,
    ai_recommendations TEXT,
    images_count INTEGER,
    created_at TIMESTAMP
);

-- AI predictions (แยกเก็บ)
CREATE TABLE ai_predictions (
    id INTEGER PRIMARY KEY,
    screening_id INTEGER,
    model_version TEXT,
    raw_predictions TEXT,           -- JSON ดิบจากโมเดล
    processing_time_ms REAL,
    created_at TIMESTAMP
);

-- Dataset records (84,922 rows จาก Kaggle)
CREATE TABLE dataset_records (
    id INTEGER PRIMARY KEY,
    age INTEGER, gender TEXT,
    tobacco_use TEXT, alcohol_use TEXT,
    betel_quid_use TEXT,
    oral_health_status TEXT,
    treatment_type TEXT,
    outcome TEXT,
    source TEXT
);
```

---

## 12. RAG Service

### 12.1 Data Source

- **Kaggle Dataset**: 84,922 cases ของผู้ป่วยมะเร็งช่องปาก
- นำเข้าผ่าน `database.import_kaggle_dataset()`
- เก็บใน table `dataset_records`

### 12.2 Context Building

```python
def build_comprehensive_context(
    patient_id, detection_results, risk_factors, patient_age, patient_gender
) -> str:
    """
    รวม context ทั้งหมดเป็น string สำหรับส่งให้ LLM:
    1. ข้อมูลผู้ป่วย (ถ้ามี)
    2. ผลตรวจ (classes + severity + confidence)
    3. เคสที่คล้ายจาก dataset
    4. สถิติทางการแพทย์ (เพศ, อายุ, ปัจจัยเสี่ยง)
    5. Risk assessment context
    """
```

---

## 13. LLM Integration (OpenRouter)

### 13.1 การทำงาน

```
Detection Results + RAG Context
    │
    ▼
OpenRouter API → GPT-4o-mini
    │
    ▼
คำแนะนำภาษาไทย:
  - สรุปผลตรวจ
  - ระดับความเสี่ยง
  - คำแนะนำเฉพาะบุคคล
  - ควรพบแพทย์หรือไม่
  - วิธีดูแลตัวเอง
```

### 13.2 Vision Analysis (Optional)

```
ภาพช่องปาก (base64) + ผลตรวจ
    │
    ▼
OpenRouter API → GPT-4o (Vision)
    │
    ▼
การวิเคราะห์ภาพเพิ่มเติมจาก LLM
(ไม่ใช่ primary detection — เป็น second opinion)
```

### 13.3 Fallback

ถ้า API ไม่ตอบ → ใช้ `_get_fallback_recommendations()` สร้างคำแนะนำจาก template ตาม severity level

---

## 14. Hardware — GPIO & อุปกรณ์

### 14.1 GPIO Pin Map

| GPIO | อุปกรณ์ | หน้าที่ |
|------|---------|--------|
| GPIO 18 | UV-C LED | ฆ่าเชื้อโรคกล้อง (PWM) |
| GPIO 12 | Servo 1 | ควบคุมมุมกล้อง (pan) |
| GPIO 13 | Servo 2 | ควบคุมมุมกล้อง (tilt) |
| GPIO 5 | Linear Actuator IN1 | เลื่อนกล้องเข้า |
| GPIO 6 | Linear Actuator IN2 | เลื่อนกล้องออก |

### 14.2 UV-C Sterilization

```python
# เปิด UV 30 วินาที → ปิดอัตโนมัติ
# ใช้หลังจากตรวจแต่ละคน
hardware.set_uv(True)   # เปิด
hardware.set_uv(False)  # ปิด
```

### 14.3 Camera Settings (USB)

```python
# Resolution: 1280×720 (HD)
# FPS: 30
# Format: MJPG
# Autofocus: ON
# Exposure: -7 (ลดแสงจ้า)
# Brightness: 100
# Contrast: 40
# Saturation: 65
```

### 14.4 Mac Compatibility

```python
# GPIO: ใช้ simulation mode (GPIO_AVAILABLE = False)
# Camera: ใช้ default backend แทน V4L2
# Platform detection: platform.system() → "Linux" (Pi) / "Darwin" (Mac)
```

---

## 15. WebSocket Protocol

### 15.1 Connection

```
Client → ws://<host>:8000/ws
```

### 15.2 Message Format

```json
// Client → Server
{
    "type": "COMMAND_NAME",
    "data": { ... }
}

// Server → Client
{
    "type": "response_type",
    "data": { ... }
}
```

### 15.3 Commands Reference

| Client → Server | Response | คำอธิบาย |
|-----------------|----------|---------|
| `START_CAMERA` | `camera_frame` (continuous) | เริ่ม stream ภาพ base64 |
| `STOP_CAMERA` | `camera_stopped` | หยุด stream |
| `CAPTURE_IMAGE` | `image_captured` | ถ่ายภาพ + ส่ง base64 กลับ |
| `ANALYZE_MULTI_ANGLE` | `multi_angle_result` | ส่ง 4 ภาพ → ได้ผลตรวจ |
| `SET_UV {state: true}` | `uv_status` | เปิด/ปิด UV-C |
| `SAVE_PATIENT {...}` | `patient_saved` | บันทึกข้อมูลผู้ป่วย |
| `GET_LLM_RECOMMENDATIONS` | `llm_result` | ขอคำแนะนำจาก GPT-4o |

---

## 16. REST API Endpoints

| Method | Endpoint | Request | Response |
|--------|----------|---------|----------|
| `GET` | `/` | — | HTML (Web App) |
| `GET` | `/api/status` | — | `{hardware, camera, model, dataset}` |
| `POST` | `/api/hardware/home` | — | `{success, message}` |
| `POST` | `/api/analyze_images` | `{images: [base64...]}` | `{success, detections, severity_stats, risk_assessment}` |
| `POST` | `/api/analyze_with_llm` | `{detection_results, patient_info}` | `{success, recommendations}` |
| `GET` | `/results/{ref_id}` | — | `{screening_result}` |

---

## 17. การติดตั้งและรัน

### 17.1 บน Raspberry Pi 5

```bash
# 1. Clone
git clone https://github.com/techit45/Ferng.git
cd Ferng

# 2. สร้าง virtual environment
python3.11 -m venv venv
source venv/bin/activate

# 3. ลง dependencies
cd backend
pip install -r requirements.txt
pip install RPi.GPIO  # เฉพาะ Pi

# 4. รัน
python main.py
# → Server at http://0.0.0.0:8000

# 5. เปิด Browser
# http://localhost:8000 หรือ http://<pi-ip>:8000
```

### 17.2 บน Mac / PC

```bash
# 1. Clone
git clone https://github.com/techit45/Ferng.git
cd Ferng

# 2. สร้าง virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. ลง dependencies (มี ultralytics + PyTorch)
cd backend
pip install -r requirements.txt

# 4. รัน
python main.py
# → ใช้ .pt model โดยตรง (เร็วกว่า)
# → GPIO จะเป็น simulation mode
# → กล้องใช้ default backend (ไม่ใช่ V4L2)
```

### 17.3 Shell Scripts

| Script | หน้าที่ |
|--------|--------|
| `start_smart_oral_station.sh` | เริ่มทั้งระบบ (Backend + Web UI) |
| `start_backend_only.sh` | เริ่มเฉพาะ Backend |
| `start_web_ui.sh` | เริ่มเฉพาะ Web UI |
| `start_kivy_app.sh` | เริ่ม Kivy App |
| `start_dev.sh` | Development mode (auto-reload) |
| `stop_smart_oral_station.sh` | หยุดทั้งระบบ |
| `stop_web_ui.sh` | หยุด Web UI |
| `deploy_production.sh` | Deploy production |

---

## 18. ความเข้ากันได้ข้ามแพลตฟอร์ม

### 18.1 Detector Priority ตามแพลตฟอร์ม

| แพลตฟอร์ม | Detector ที่ใช้ | เหตุผล |
|----------|----------------|--------|
| **Mac (Apple Silicon)** | `UltralyticsDetector` (.pt + MPS GPU) | เร็วสุด, แม่นสุด |
| **Mac (Intel)** | `UltralyticsDetector` (.pt + CPU) | แม่นสุด |
| **PC (NVIDIA GPU)** | `UltralyticsDetector` (.pt + CUDA) | เร็วสุด |
| **Raspberry Pi (64-bit OS)** | `UltralyticsDetector` (.pt + CPU) | ถ้าลง PyTorch ได้ |
| **Raspberry Pi (32-bit OS)** | `TFLiteDetector` (.tflite) | PyTorch ไม่รองรับ armv8l |
| **Raspberry Pi (fallback)** | `OpenCVDNNDetector` (.onnx) | ถ้า TFLite ไม่ได้ |
| **ไม่มี Internet** | ทุก local detector | ไม่ต้อง Cloud |
| **มี Internet** | `CloudAPIDetector` | ถ้าเลือก use_cloud_api=True |

### 18.2 Hardware Fallbacks

```python
# GPIO (Pi only)
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except:
    GPIO_AVAILABLE = False  # Mac/PC → simulation mode

# Camera backend
if platform.system() == "Linux":
    cap = cv2.VideoCapture(id, cv2.CAP_V4L2)  # Pi
else:
    cap = cv2.VideoCapture(id)  # Mac/PC

# ถ้าหากล้องไม่เจอ → ใช้ dummy stream
```

---

## 19. Testing

### 19.1 Test Files

| ไฟล์ | ทดสอบอะไร |
|------|----------|
| `test_ai_detector.py` | ONNX detector + detection accuracy |
| `test_mock_detection.py` | Mock detector + result format |
| `test_preprocessing.py` | Image preprocessing pipeline |
| `test_advanced_enhancement.py` | Aggressive enhancement |
| `test_database.py` | SQLite CRUD operations |
| `test_dataset.py` | Kaggle dataset import |
| `test_rag.py` | RAG context building |
| `test_camera_fps.py` | Camera FPS benchmark |

### 19.2 รันทดสอบ

```bash
cd backend
source ../venv/bin/activate

# ทดสอบทีละตัว
python test_ai_detector.py
python test_database.py
python test_rag.py

# ทดสอบ detector factory
python -c "
from tflite_detector import get_detector
d = get_detector()
print(f'Detector: {type(d).__name__}')
print(f'Classes: {d.CLASS_NAMES}')
"
```

---

## 20. ข้อจำกัดและแผนพัฒนา

### 20.1 ข้อจำกัดปัจจุบัน

| ข้อจำกัด | รายละเอียด |
|---------|-----------|
| **PyTorch บน Pi 32-bit** | Raspberry Pi OS (armhf) ลง PyTorch ไม่ได้ → ต้องใช้ TFLite/ONNX |
| **Dataset imbalance** | cancer_inner มี 3,059 annotations แต่ herpes_inner มีแค่ 76 |
| **LLM ต้องมี Internet** | OpenRouter API ต้อง online (detection ทำ offline ได้) |
| **กล้อง USB quality** | ภาพ 720p จากกล้อง USB คุณภาพต่ำกว่าภาพ training |
| **Single user** | รองรับ 1 client ต่อครั้ง |

### 20.2 แผนพัฒนาต่อ

- [ ] Export โมเดลเป็น ONNX ที่ optimized มากขึ้น (quantized)
- [ ] รองรับ Raspberry Pi 64-bit OS เพื่อใช้ .pt ได้
- [ ] เพิ่ม offline LLM (เช่น Llama 3 on-device)
- [ ] เพิ่ม dataset สำหรับ class ที่ข้อมูลน้อย (herpes_inner, cancer_outer)
- [ ] Patient history tracking + trend analysis
- [ ] Multi-user + authentication
- [ ] Export ผลตรวจเป็น PDF

---

## License & Credits

- **โปรเจค:** Smart Oral Station — HSIL Hackathon 2026
- **GitHub:** https://github.com/techit45/Ferng
- **AI Model:** YOLOv8 trained on Roboflow (7 classes, 2,865 images, 4,834 annotations)
- **Dataset:** Kaggle oral cancer dataset (84,922 cases)
- **LLM:** OpenRouter → OpenAI GPT-4o / GPT-4o-mini

---

> 📌 **เอกสารนี้สร้างเมื่อ:** เมษายน 2026
> **รวมทั้งหมด:** ~18,250 บรรทัดโค้ด, 43 ไฟล์, 3 frontend frameworks, 5 detector backends
