# AI Models Directory

วางไฟล์โมเดล ONNX ที่นี่

## Required Model

**ไฟล์:** `best.onnx`  
**ประเภท:** Object Detection (YOLOv5/v8)  
**Classes:** 7 classes
- cancer_inner
- Normal
- ulcer
- herpes_outer
- injury
- cancer_outer
- herpes_inner

## วิธีใช้งาน

1. วางไฟล์ `best.onnx` ในโฟลเดอร์นี้
2. ติดตั้ง dependencies:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
3. รันระบบ:
   ```bash
   cd ..
   ./start_web_ui.sh
   ```

## การทำงาน

- ถ้า **มีโมเดล** → ใช้ ONNX Runtime วิเคราะห์จริง
- ถ้า **ไม่มีโมเดล** → ใช้ Mock Detection (สำหรับทดสอบ)

## ข้อมูลโมเดล

- **Input:** 640x640 RGB image
- **Output:** Bounding boxes + class probabilities
- **Confidence Threshold:** 0.5 (ปรับได้)
- **NMS Threshold:** 0.45

## Performance

- **Raspberry Pi 5:** ~2-3 วินาที/ภาพ
- **Desktop:** ~0.5-1 วินาที/ภาพ
- **4 ภาพ:** ~8-12 วินาที (Pi 5)

## การปรับแต่ง

แก้ไขใน `backend/ai_detector.py`:
```python
detector = get_detector(
    model_path="backend/models/best.onnx",
    conf_threshold=0.5,  # เปลี่ยนที่นี่
    iou_threshold=0.45
)
```
