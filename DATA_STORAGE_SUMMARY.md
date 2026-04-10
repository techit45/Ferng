# Smart Oral Station - ระบบจัดเก็บข้อมูลและ Dataset

## 📊 สรุปการตรวจสอบและติดตั้ง

### ✅ ผลการทดสอบ

#### 1. **Kaggle Dataset Download**
```python
import kagglehub
path = kagglehub.dataset_download("ankushpanday2/oral-cancer-prediction-dataset")
```

**ผลลัพธ์:**
- ✅ ดาวน์โหลดสำเร็จ
- 📁 Path: `/home/ferng/.cache/kagglehub/datasets/ankushpanday2/oral-cancer-prediction-dataset/versions/1/`
- 📄 ไฟล์: `oral_cancer_prediction_dataset.csv` (10.09 MB)

#### 2. **Dataset Information**
- **จำนวนข้อมูล**: 84,922 records
- **จำนวนคอลัมน์**: 25 columns
- **ไม่มีข้อมูลสูญหาย**: Missing values = 0

#### 3. **Dataset Statistics**
```
Total Records:     84,922
Cancer Cases:      42,349 (49.9%)
Non-Cancer Cases:  42,573 (50.1%)

Age Statistics:
- Average:         54.5 years
- Min:             18 years
- Max:             90+ years

Gender Distribution:
- Male:            60,351 (71.1%)
- Female:          24,571 (28.9%)
```

### 📋 คอลัมน์ในDataset

#### ข้อมูลประชากร (Demographics)
1. **ID**: หมายเลขอ้างอิง
2. **Country**: ประเทศ
3. **Age**: อายุ
4. **Gender**: เพศ

#### ปัจจัยเสี่ยง (Risk Factors)
5. **Tobacco Use**: การสูบบุหรี่
6. **Alcohol Consumption**: การดื่มแอลกอฮอล์
7. **HPV Infection**: การติดเชื้อ HPV
8. **Betel Quid Use**: การเคี้ยวหมาก
9. **Chronic Sun Exposure**: การโดนแดดเรื้อรัง
10. **Poor Oral Hygiene**: สุขอนามัยในช่องปากไม่ดี
11. **Diet (Fruits & Vegetables Intake)**: การรับประทานผักและผลไม้
12. **Family History of Cancer**: ประวัติครอบครัวเป็นมะเร็ง
13. **Compromised Immune System**: ภูมิคุ้มกันอ่อนแอ

#### อาการ (Symptoms)
14. **Oral Lesions**: แผลในช่องปาก
15. **Unexplained Bleeding**: เลือดออกที่อธิบายไม่ได้
16. **Difficulty Swallowing**: กลืนลำบาก
17. **White or Red Patches in Mouth**: จุดขาวหรือแดงในช่องปาก
18. **Tumor Size (cm)**: ขนาดของก้อน (ถ้ามี)

#### ข้อมูลการรักษา (Treatment Information)
19. **Cancer Stage**: ระยะของมะเร็ง (0-4)
20. **Treatment Type**: ประเภทการรักษา
21. **Survival Rate (5-Year, %)**: อัตราการรอดชีวิต 5 ปี
22. **Cost of Treatment (USD)**: ค่าใช้จ่ายในการรักษา
23. **Economic Burden (Lost Workdays per Year)**: ภาระทางเศรษฐกิจ

#### การวินิจฉัย (Diagnosis)
24. **Early Diagnosis**: การวินิจฉัยเร็ว (Yes/No)
25. **Oral Cancer (Diagnosis)**: ผลการวินิจฉัยมะเร็งในช่องปาก (Yes/No)

---

## 🗄️ โครงสร้างฐานข้อมูล SQLite

### Tables Created

#### 1. **patients** - ข้อมูลผู้ป่วย
```sql
- id (PRIMARY KEY)
- patient_id (UNIQUE) - รหัสผู้ป่วย
- name - ชื่อ
- age - อายุ
- gender - เพศ
- country - ประเทศ
- phone - เบอร์โทร
- email - อีเมล
- created_at, updated_at - เวลาสร้าง/แก้ไข
```

#### 2. **risk_factors** - ปัจจัยเสี่ยง
```sql
- id (PRIMARY KEY)
- patient_id (FOREIGN KEY)
- tobacco_use - การสูบบุหรี่
- alcohol_consumption - การดื่มแอลกอฮอล์
- hpv_infection - การติดเชื้อ HPV
- betel_quid_use - การเคี้ยวหมาก
- chronic_sun_exposure - การโดนแดด
- poor_oral_hygiene - สุขภาพช่องปาก
- diet_fruits_vegetables - การทานผักผลไม้
- family_history_cancer - ประวัติครอบครัว
- compromised_immune_system - ภูมิคุ้มกัน
- created_at
```

#### 3. **screening_results** - ผลการตรวจ
```sql
- id (PRIMARY KEY)
- reference_id (UNIQUE) - รหัสอ้างอิง
- patient_id (FOREIGN KEY)
- scan_date - วันที่ตรวจ
- duration_seconds - ระยะเวลา
- total_detections - จำนวนที่ตรวจพบ
- high_priority_count - จำนวนเร่งด่วน
- overall_status - สถานะโดยรวม
- detections_json - รายละเอียด (JSON)
- image_path - ที่อยู่รูปภาพ
- created_at
```

#### 4. **symptoms** - อาการ
```sql
- id (PRIMARY KEY)
- screening_id (FOREIGN KEY)
- oral_lesions - แผลในช่องปาก
- unexplained_bleeding - เลือดออก
- difficulty_swallowing - กลืนลำบาก
- white_red_patches - จุดขาวแดง
- tumor_size_cm - ขนาดก้อน
- notes - หมายเหตุ
- created_at
```

#### 5. **ai_predictions** - ผล AI
```sql
- id (PRIMARY KEY)
- screening_id (FOREIGN KEY)
- model_version - เวอร์ชันโมเดล
- prediction_class - ผลการทำนาย
- confidence_score - ความเชื่อมั่น
- risk_score - คะแนนความเสี่ยง
- recommendations_json - คำแนะนำ (JSON)
- created_at
```

#### 6. **dataset_records** - ข้อมูล Kaggle Dataset
```sql
- id (PRIMARY KEY)
- dataset_id - ID จาก Kaggle
- [25 คอลัมน์ตามข้อมูล Kaggle]
- created_at
```

---

## 🔧 การใช้งาน Database Module

### ตัวอย่างการใช้งาน:

```python
from database import Database, get_database

# Initialize database
db = get_database()

# 1. Create Patient
patient_data = {
    "name": "John Doe",
    "age": 45,
    "gender": "Male",
    "country": "Thailand",
    "phone": "0812345678",
    "email": "john@example.com"
}
patient_id = db.create_patient(patient_data)

# 2. Save Risk Factors
risk_data = {
    "tobacco_use": "Yes",
    "alcohol_consumption": "Moderate",
    "hpv_infection": "No",
    "poor_oral_hygiene": "No"
}
db.save_risk_factors(patient_id, risk_data)

# 3. Save Screening Result
screening_data = {
    "reference_id": "SOS-1234567890-1234",
    "patient_id": patient_id,
    "duration_seconds": 120,
    "total_detections": 2,
    "high_priority_count": 1,
    "overall_status": "Requires Attention",
    "detections": [
        {"class": "Lesion", "score": 0.85, "bbox": [100, 150, 50, 50]}
    ]
}
screening_id = db.save_screening_result(screening_data)

# 4. Get Patient History
screenings = db.get_patient_screenings(patient_id, limit=10)

# 5. Import Kaggle Dataset (one-time)
count = db.import_kaggle_dataset("/path/to/dataset.csv")

# 6. Get Dataset Statistics
stats = db.get_dataset_stats()
print(f"Total records: {stats['total_records']}")
print(f"Cancer cases: {stats['cancer_cases']}")
```

---

## 📦 ไฟล์ที่สร้าง

### 1. **database.py** - Database Module
- Class `Database`: ระบบจัดการฐานข้อมูล
- ฟังก์ชัน CRUD ครบชุด
- Support SQLite
- Auto-create tables
- Singleton pattern

### 2. **test_dataset.py** - ทดสอบดาวน์โหลด Dataset
- ดาวน์โหลด Kaggle dataset
- แสดงข้อมูลทั้งหมด
- วิเคราะห์โครงสร้าง

### 3. **test_database.py** - ทดสอบ Database
- ทดสอบ CRUD operations
- Import dataset
- แสดงสถิติ

### 4. **test_smart_oral_station.db** - Database File
- ขนาด: 11 MB
- Records: 84,922 records จาก Kaggle
- พร้อมใช้งาน

---

## 🎯 ขั้นตอนต่อไป

### 1. Integration กับ Backend API
- เพิ่ม endpoints สำหรับจัดการข้อมูลผู้ป่วย
- API สำหรับ CRUD operations
- รองรับ QR Code lookup

### 2. AI Model Training
- ใช้ Kaggle dataset ฝึก ML model
- Feature engineering จากปัจจัยเสี่ยง
- Predict oral cancer risk

### 3. Patient Portal
- หน้าเว็บสำหรับผู้ป่วย
- ดูประวัติการตรวจ
- Risk assessment

### 4. Analytics Dashboard
- สถิติการใช้งาน
- Trends analysis
- Risk factor correlation

---

## 📝 สรุป

✅ **สิ่งที่ทำสำเร็จ:**
1. ติดตั้ง kagglehub และ pandas
2. ดาวน์โหลด Kaggle dataset (84,922 records)
3. สร้าง Database schema ครบถ้วน (6 tables)
4. Import dataset เข้า SQLite สำเร็จ
5. ทดสอบการทำงานทั้งหมดผ่าน

✅ **พร้อมใช้งานสำหรับ:**
- เก็บข้อมูลผู้ป่วย
- บันทึกผลการตรวจ
- ฝึก AI model ด้วย 84,922 samples
- วิเคราะห์ปัจจัยเสี่ยง

🎉 **ระบบพร้อมนำไปพัฒนาต่อได้เลย!**
