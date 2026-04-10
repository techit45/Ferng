# Multi-Angle Detection Result Screen

## ฟีเจอร์ใหม่ที่เพิ่ม

### 1. 📸 **แสดงภาพ 4 มุม** (Grid View)
- ภาพจากกล้องทั้ง 4 มุม: Front, Left Cheek, Right Cheek, Palate/Tongue
- แสดงเป็น grid 2x2 ที่สวยงาม
- มี border สีแดงเมื่อพบความผิดปกติในมุมนั้น

### 2. 🔍 **กดดูภาพแบบขยาย** (Image Viewer)
- กดที่ภาพใดก็ได้เพื่อดูแบบเต็มจอ
- รองรับ **pinch-to-zoom** (ซูมได้ 0.5x - 4x)
- แสดง bounding boxes พร้อมรายละเอียดที่พบ
- ปุ่ม Reset Zoom เพื่อกลับสู่มุมมองปกติ

### 3. 👁️ **ปุ่ม Toggle แสดง/ซ่อน Bounding Boxes**
- ปุ่ม "แสดงจุดที่ตรวจพบ" / "ซ่อนจุดที่ตรวจพบ" ด้านบน
- สามารถกดเปิด/ปิดได้ทั้งในหน้าหลักและหน้าขยาย
- Bounding boxes แสดงสีตามความรุนแรง:
  - 🔴 แดง: CRITICAL (cancer)
  - 🟠 ส้ม: HIGH (ulcer)
  - 🟡 เหลือง: MODERATE (herpes)
  - 🔵 น้ำเงิน: LOW (injury)
  - 🟢 เขียว: NORMAL

### 4. 📊 **แสดงผลการวิเคราะห์แบบละเอียด**
- **การประเมินความเสี่ยง** (Risk Assessment)
  - ระดับ: Low, Medium, High
  - คะแนน 0-100
  - คำแนะนำภาษาไทย

- **สถิติความรุนแรง** (Severity Statistics)
  - จำนวนแต่ละระดับ: วิกฤต, สูง, ปานกลาง, ต่ำ, ปกติ
  - แสดงกราฟสี

- **รายละเอียดที่ตรวจพบ**
  - แยกตามมุมกล้อง
  - แสดงชื่อโรค, confidence score, คำอธิบาย

## 📁 Files Created

```
flutter_app/lib/
├── models/
│   └── multi_angle_result.dart          # Models for multi-angle detection
├── widgets/
│   └── detection_image_viewer.dart      # Image viewer with bounding boxes
└── screens/
    └── multi_angle_result_screen.dart   # New result screen
```

## 🔧 การใช้งาน

### 1. Import Models และ Widgets

```dart
import 'package:flutter_app/models/multi_angle_result.dart';
import 'package:flutter_app/screens/multi_angle_result_screen.dart';
```

### 2. สร้าง MultiAngleDetectionResult จาก JSON

```dart
// จาก Backend API response
final jsonResponse = {
  "detected": true,
  "total_detections": 3,
  "angle_results": [
    {
      "angle": "Front",
      "angle_index": 0,
      "detections": [...],
      "detection_count": 1,
      "image_base64": "..."
    },
    // ... 3 angles more
  ],
  "severity_stats": {...},
  "risk_assessment": {...},
  "model_version": "TFLite YOLOv8",
  "confidence_threshold": 0.5
};

final result = MultiAngleDetectionResult.fromJson(jsonResponse);
```

### 3. แสดงผล ResultScreen

```dart
Navigator.push(
  context,
  MaterialPageRoute(
    builder: (context) => MultiAngleResultScreen(
      result: result,
    ),
  ),
);
```

## 🎨 UI Components

### DetectionImageViewer
แสดงภาพพร้อม bounding boxes

```dart
DetectionImageViewer(
  imageBase64: "base64_string",
  detections: [Detection(...), Detection(...)],
  showDetections: true,  // toggle on/off
  onTap: () {
    // Handle tap to open full screen
  },
)
```

### FullScreenImageViewer
Modal แสดงภาพเต็มจอพร้อม zoom

```dart
Navigator.push(
  context,
  MaterialPageRoute(
    builder: (context) => FullScreenImageViewer(
      imageBase64: angleResult.imageBase64,
      detections: angleResult.detections,
      title: "Front View",
    ),
  ),
);
```

## 📐 Bounding Box Drawing

System จะวาด bounding boxes โดยอัตโนมัติ:
- ใช้ `CustomPainter` สำหรับวาด
- Scale ตาม image size จริง
- แสดง label พร้อม confidence score
- สีตาม severity level

## 🔄 Integration กับ Backend

Backend ต้อง return ข้อมูลในรูปแบบ:

```python
{
  "detected": True,
  "total_detections": 3,
  "angle_results": [
    {
      "angle": "Front",
      "angle_index": 0,
      "detections": [
        {
          "bbox": [x1, y1, x2, y2],
          "score": 0.95,
          "class_id": 0,
          "class_name": "cancer_inner",
          "severity": 5,
          "priority": "CRITICAL",
          "color": [0, 0, 255],  # BGR
          "description": "มะเร็งช่องปากด้านใน - ต้องรีบปรึกษาแพทย์ทันที"
        }
      ],
      "detection_count": 1,
      "image_base64": "..."  # base64 encoded image
    }
  ],
  "severity_stats": {
    "critical_count": 1,
    "high_count": 0,
    "moderate_count": 0,
    "low_count": 0,
    "normal_count": 0,
    "class_distribution": {"cancer_inner": 1}
  },
  "risk_assessment": {
    "risk_level": "High",
    "risk_score": 90,
    "recommendation": "⚠️ พบความผิดปกติร้ายแรง - กรุณาพบแพทย์ทันที",
    "max_severity": 5,
    "avg_severity": 5.0,
    "total_findings": 1
  },
  "model_version": "TFLite YOLOv8",
  "confidence_threshold": 0.5
}
```

## ✨ Features Summary

| Feature | Description | Status |
|---------|-------------|--------|
| 4 Angle Grid | แสดงภาพ 4 มุมเป็น grid | ✅ |
| Tap to Enlarge | กดดูภาพแบบขยาย | ✅ |
| Pinch to Zoom | ซูมภาพได้ 0.5-4x | ✅ |
| Toggle Detections | เปิด/ปิดการแสดง bounding boxes | ✅ |
| Color-coded Boxes | สีตามความรุนแรง | ✅ |
| Risk Assessment | ประเมินความเสี่ยงโดยรวม | ✅ |
| Severity Stats | สถิติความรุนแรง | ✅ |
| Detection Details | รายละเอียดแต่ละจุดที่พบ | ✅ |
| Thai Language | รองรับภาษาไทย | ✅ |

## 🎯 Next Steps

1. อัปเดต AppStateProvider ให้รองรับ MultiAngleDetectionResult
2. แก้ WebSocket service ให้รับข้อมูล multi-angle
3. อัปเดต backend endpoint ให้ return ข้อมูลพร้อม images
4. ทดสอบกับ backend จริง

## 📝 Example Usage in App Flow

```dart
// 1. Capture images from 4 angles
await appState.captureMultiAngle();

// 2. Backend processes and returns result
final result = await appState.getMultiAngleResult();

// 3. Navigate to result screen
Navigator.push(
  context,
  MaterialPageRoute(
    builder: (context) => MultiAngleResultScreen(
      result: result,
    ),
  ),
);
```

## 🐛 Troubleshooting

### ภาพไม่แสดง
- ตรวจสอบว่า `imageBase64` ไม่เป็น null
- ตรวจสอบ base64 encoding ถูกต้อง

### Bounding boxes ไม่แสดง
- ตรวจสอบว่า `showDetections = true`
- ตรวจสอบว่า `detections` array ไม่ว่าง

### สีไม่ถูกต้อง
- Backend ต้องส่ง color ในรูปแบบ BGR [b, g, r]
- Flutter จะ convert เป็น RGB อัตโนมัติ
