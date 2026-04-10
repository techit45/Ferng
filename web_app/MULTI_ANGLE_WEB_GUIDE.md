# Multi-Angle Detection - Web App Guide

## ✅ การติดตั้งเสร็จสมบูรณ์

ระบบ Multi-Angle Detection สำหรับเว็บแอปได้ถูกเพิ่มเข้าไปแล้ว!

---

## 📁 ไฟล์ที่เพิ่ม/แก้ไข

### 1. ไฟล์ใหม่
- ✅ [`multi_angle.js`](multi_angle.js) - JavaScript module สำหรับ multi-angle detection

### 2. ไฟล์ที่แก้ไข
- ✅ [`index.html`](index.html) - เพิ่ม:
  - Script tag สำหรับ multi_angle.js
  - Toggle detection button
  - Full-screen image viewer modal

---

## 🎯 ฟีเจอร์ที่เพิ่ม

### 1. ถ่ายภาพ 4 มุม
- ✅ กดที่ช่องว่าง (slot) เพื่อเปิดกล้อง
- ✅ ถ่ายภาพแต่ละมุม: หน้าตรง, แก้มซ้าย, แก้มขวา, เพดาน/ลิ้น
- ✅ ลบและถ่ายใหม่ได้

### 2. วิเคราะห์ด้วย AI
- ✅ กดปุ่ม "วิเคราะห์ผล AI" เมื่อถ่ายครบ 4 ภาพ
- ✅ ส่งภาพไป backend ผ่าน WebSocket (ANALYZE_MULTI_ANGLE)
- ✅ แสดง loading screen ระหว่างรอ

### 3. แสดงผลการวิเคราะห์
- ✅ แสดงภาพทั้ง 4 มุมเป็น grid
- ✅ วาด bounding boxes บนภาพ (ด้วย canvas overlay)
- ✅ แสดงระดับความเสี่ยง (Risk Level)
- ✅ แสดงคะแนนความเสี่ยง (Risk Score)
- ✅ แสดงคำแนะนำจาก AI

### 4. ปุ่ม Toggle Detection
- ✅ ปุ่มแสดง/ซ่อน bounding boxes
- ✅ เปลี่ยนไอคอนและข้อความ

### 5. Click to Enlarge
- ✅ กดที่ภาพใดก็ได้เพื่อดูแบบเต็มจอ
- ✅ แสดง bounding boxes ในโหมดขยาย
- ✅ แสดงรายการการตรวจพบด้านล่าง

---

## 🔄 การทำงานของระบบ

```
1. หน้าแรก (Landing)
   ↓ กด "START SCANNING"

2. กรอกข้อมูลผู้ป่วย (Form)
   ↓ กด "ถัดไป: ถ่ายภาพช่องปาก"

3. ถ่ายภาพ 4 มุม (Capture)
   - กดแต่ละ slot เพื่อเปิดกล้อง
   - กดปุ่มถ่ายภาพ
   - ทำซ้ำ 4 ครั้ง
   ↓ กด "วิเคราะห์ผล AI"

4. กำลังวิเคราะห์ (Loading)
   - ส่ง ANALYZE_MULTI_ANGLE command
   - backend ประมวลผล
   - รอผลจาก multi_angle_result
   ↓ รับผลอัตโนมัติ

5. แสดงผล (Results)
   - แสดงภาพ 4 มุม พร้อม bounding boxes
   - แสดง risk assessment
   - Toggle detections on/off
   - Click to enlarge ภาพ
```

---

## 📡 WebSocket Communication

### ส่งคำสั่ง (Frontend → Backend)

```javascript
{
  "command": "ANALYZE_MULTI_ANGLE",
  "images": [
    "base64_image_1",
    "base64_image_2",
    "base64_image_3",
    "base64_image_4"
  ]
}
```

### รับผลลัพธ์ (Backend → Frontend)

```javascript
{
  "type": "multi_angle_result",
  "data": {
    "detected": true,
    "total_detections": 2,
    "angle_results": [
      {
        "angle": "Front",
        "angle_index": 0,
        "detections": [
          {
            "bbox": [x1, y1, x2, y2],
            "score": 0.92,
            "class_id": 0,
            "class_name": "cancer_inner",
            "severity": 5,
            "priority": "CRITICAL",
            "color": [0, 0, 255],  // BGR format
            "description": "มะเร็งช่องปากด้านใน..."
          }
        ],
        "detection_count": 1,
        "image_base64": "..."
      },
      // ... 3 more angles
    ],
    "severity_stats": {
      "critical_count": 1,
      "high_count": 1,
      "moderate_count": 0,
      "low_count": 0,
      "normal_count": 0
    },
    "risk_assessment": {
      "risk_level": "High",
      "risk_score": 88,
      "recommendation": "⚠️ พบความผิดปกติร้ายแรง...",
      "max_severity": 5,
      "avg_severity": 4.5
    }
  }
}
```

---

## 🎨 Bounding Box Drawing

Bounding boxes ถูกวาดโดย:
1. สร้าง `<canvas>` overlay บนภาพ
2. วาด rectangle ด้วยสี BGR (แปลงเป็น RGB)
3. วาด label พร้อม confidence score
4. แสดง/ซ่อนได้ด้วย `toggleDetections()`

**สี Bounding Boxes:**
- 🔴 Red (255,0,0 RGB) = CRITICAL
- 🟠 Orange (255,165,0 RGB) = HIGH
- 🟡 Yellow (255,255,0 RGB) = MODERATE
- 🔵 Blue (0,0,255 RGB) = LOW
- 🟢 Green (0,255,0 RGB) = NORMAL

---

## 🚀 วิธีใช้งาน

### 1. เริ่ม Backend Server

```bash
cd backend
python main.py
```

Backend จะฟังที่ `http://0.0.0.0:8000`

### 2. เปิด Web App

เปิดเว็บเบราว์เซอร์ไปที่:
```
http://localhost:8000
```

หรือใช้ IP address ของเครื่อง:
```
http://192.168.1.XXX:8000
```

### 3. ใช้งานบน Raspberry Pi

- เปิด Chromium ในโหมด Fullscreen/Kiosk
- เชื่อมต่อกล้อง USB/Intraoral camera
- ใช้ touchscreen เพื่อควบคุม

### 4. ทดสอบ Multi-Angle Detection

1. คลิก "START SCANNING"
2. กรอกข้อมูลผู้ป่วย
3. กดถัดไป
4. ถ่ายภาพ 4 มุม (กดแต่ละ slot)
5. กด "วิเคราะห์ผล AI"
6. รอ 2-5 วินาที
7. ดูผลใน Result Screen
8. ทดลองกด Toggle Detection
9. ทดลองกดที่ภาพเพื่อขยาย

---

## 🧪 การทดสอบ

### ทดสอบ WebSocket
```javascript
// ใน Browser Console
window.multiAngleData
// ควรแสดง: { capturedImages: [...], analysisResult: {...}, ... }
```

### ทดสอบ Bounding Boxes
```javascript
// Toggle detections
toggleDetections()

// ตรวจสอบ canvas elements
document.querySelectorAll('.bbox-canvas')
```

### ทดสอบ Image Viewer
```javascript
// เปิด viewer สำหรับมุมแรก
const angleData = window.multiAngleData.analysisResult.angle_results[0];
openImageViewer(0, angleData);
```

---

## 📝 Functions ที่สำคัญ

### จาก multi_angle.js

| Function | คำอธิบาย |
|----------|----------|
| `openCamera(angleIndex)` | เปิดกล้องสำหรับมุมที่กำหนด |
| `capture()` | ถ่ายภาพและบันทึกลง slot |
| `deleteImage(angleIndex)` | ลบภาพที่ถ่ายแล้ว |
| `startAnalysis()` | ส่งภาพไป backend วิเคราะห์ |
| `handleMultiAngleResult(data)` | รับและประมวลผลจาก backend |
| `displayMultiAngleResults(data)` | แสดงผลบนหน้าจอ |
| `drawBoundingBoxesOnImage()` | วาด bounding boxes บน canvas |
| `toggleDetections()` | เปิด/ปิด bounding boxes |
| `openImageViewer()` | เปิดภาพแบบเต็มจอ |
| `closeImageViewer()` | ปิด image viewer |

---

## 🎨 CSS Classes ที่เพิ่ม

- `.bbox-canvas` - Canvas overlay สำหรับ bounding boxes
- `.img-slot.filled` - Slot ที่มีภาพแล้ว (เปลี่ยน border เป็นสีน้ำเงิน)

---

## 🐛 Troubleshooting

### ภาพไม่แสดง
- ตรวจสอบว่า WebSocket เชื่อมต่ออยู่
- ตรวจสอบ Browser Console สำหรับ error
- ตรวจสอบว่า backend กล้องทำงาน

### Bounding boxes ไม่แสดง
- ตรวจสอบว่า `window.multiAngleData.showDetections === true`
- ตรวจสอบว่ามีการตรวจพบ (detections.length > 0)
- เปิด Browser DevTools → Elements และหา `.bbox-canvas`

### WebSocket ไม่เชื่อมต่อ
- ตรวจสอบว่า backend รันอยู่
- ตรวจสอบ port 8000 ว่าเปิดอยู่
- ตรวจสอบ firewall settings

### สี Bounding Box ไม่ถูกต้อง
- Backend ส่งสี BGR format
- Frontend แปลงเป็น RGB อัตโนมัติ
- ตรวจสอบใน `drawBoundingBoxesOnImage()` function

---

## 🔄 การอัปเดตในอนาคต

### Zoom Feature (ยังไม่ได้ทำ)
เพิ่ม pinch-to-zoom ใน image viewer:
```javascript
// TODO: Add zoom with pinch gestures
let scale = 1;
container.addEventListener('wheel', (e) => {
    e.preventDefault();
    scale += e.deltaY * -0.001;
    scale = Math.min(Math.max(0.5, scale), 4);
    img.style.transform = `scale(${scale})`;
});
```

### Save to Database
เชื่อมต่อกับ database เพื่อบันทึกผล:
```javascript
// TODO: Save results to database
async function saveResults(data) {
    await fetch('/api/save_scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });
}
```

---

## ✅ สรุป

**ทุกอย่างพร้อมใช้งาน!**

เว็บแอปตอนนี้สามารถ:
- ✅ ถ่ายภาพ 4 มุม
- ✅ ส่งไป backend วิเคราะห์
- ✅ แสดงผล multi-angle detection
- ✅ วาด bounding boxes (canvas)
- ✅ Toggle แสดง/ซ่อน bounding boxes
- ✅ Click to enlarge images
- ✅ แสดง risk assessment และ recommendations

**การใช้งาน:**
1. เริ่ม backend: `python backend/main.py`
2. เปิดเว็บ: `http://localhost:8000`
3. ทดสอบ multi-angle detection!

**ไฟล์ที่สำคัญ:**
- `/web_app/index.html` - UI หลัก
- `/web_app/multi_angle.js` - Multi-angle logic
- `/backend/main.py` - WebSocket handler (ANALYZE_MULTI_ANGLE)
- `/backend/tflite_detector.py` - AI detection model

🎉 **ระบบพร้อมใช้งานแล้ว!**
