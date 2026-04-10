# Detailed Pitch Deck Content (English Version)
**Competition:** KU MedAI Innovation Challenge 2026
**Project Name:** Smart Oral Station - AI-Powered Automated Oral Cancer Screening System
**Category:** 3. Other Medical and Public Health Innovations
**Innovation Type:** 2. Clinical Triage Innovation
**Presentation Time:** 8 - 10 minutes

---

## Slide 1: The Clinical/Healthcare Problem
*(Speaking Time: ~2 minutes)*

**Slide Title:** The Oral Cancer Crisis: A Silent Threat Amidst Scarcity

**Slide Content (Bullet Points):**
*   **The "Pain Point":** 
    *   Oral cancer is a severe disease often diagnosed at a late stage.
    *   Survival rates are low if detected late, but highly treatable if found early.
    *   Initial screening relies heavily on specialized dentists, who are limited in number and concentrated in urban areas.
*   **Current Limitations:**
    *   **Scarcity:** Sub-district Health Promoting Hospitals (รพ.สต.) and remote areas lack specialized dental personnel.
    *   **Human Error:** Visual inspection can be prone to errors or inconsistencies depending on the examiner's experience.
    *   **Cost & Time:** Establishing specialized dental clinics is expensive, and patients face long waiting times.
*   **The Stakeholders:**
    *   **Patients/Public:** Lack access to rapid and accurate screening, risking late-stage diagnosis.
    *   **Dentists/Medical Staff:** Overburdened with initial screenings, leaving less time for patients who actually need treatment.
    *   **Healthcare System (Community Clinics):** Lacks efficient tools to assist in initial patient triage.

**Speaker Script:**
"Good morning/afternoon, esteemed judges. Today, our team, [Team Name], is proud to present the 'Smart Oral Station,' an innovation set to revolutionize oral cancer screening in Thailand. As you may know, oral cancer is a silent threat claiming many Thai lives, primarily due to late detection. Currently, screening relies on specialized dentists who are mostly in big cities, leaving rural areas underserved. Furthermore, visual inspections are susceptible to human error. This directly impacts patients who miss early treatment opportunities, overburdens dentists, and costs the healthcare system immensely for late-stage treatments."

---

## Slide 2: The Concept of Solution
*(Speaking Time: ~3 minutes)*

**Slide Title:** Smart Oral Station: The All-in-One Intelligent Triage System

**Slide Content (Bullet Points):**
*   **The Technology Stack:**
    *   **Hardware:** Powered by Raspberry Pi 5, high-resolution Intraoral USB Camera, automated motor control (Linear actuator & Servo) for camera positioning, and UV Sterilization.
    *   **Software Architecture:** 
        *   **Backend:** Python + FastAPI for system management and real-time WebSocket communication.
        *   **Frontend:** Flutter UI designed for a 7-inch touchscreen, featuring a user-friendly Medical-Themed UI.
    *   **AI Model:** Utilizes Deep Learning models (e.g., YOLO/MobileNet) to process live video feeds (30 FPS) for Lesion Detection, instantly displaying bounding boxes and Confidence Scores.
*   **Unique Value Proposition:**
    *   **All-in-One & Automated:** A self-contained screening station integrating hardware, software, and AI. Users (health workers or patients) can easily operate it via touchscreen, with automated camera adjustments and analysis.
    *   **Real-time Edge AI:** AI processing occurs directly on the device (Edge Computing). No waiting for lab results; it provides real-time feedback, images, and preliminary recommendations.
    *   **Accessible Triage Tool:** A highly efficient clinical triage tool that accurately identifies high-risk patients for referral to dentists.

**Speaker Script:**
"To solve this, we developed the 'Smart Oral Station,' an all-in-one intelligent screening kiosk. Our innovation seamlessly integrates Hardware, Software, and AI. At its core is a Raspberry Pi 5 working with an intraoral camera and automated motors. For software, we use a Python FastAPI backend communicating via WebSockets to a highly intuitive Flutter touchscreen UI. 
Our most significant feature is 'Real-time Edge AI.' We use Deep Learning to analyze live video at 30 FPS, detecting lesions and displaying bounding boxes with confidence scores instantly—without sending data to the cloud. This innovation acts as the 'frontline' triage in community clinics, helping health workers accurately screen and refer high-risk patients to dentists quickly."

---

## Slide 3: Market Impact & Sustainability
*(Speaking Time: ~2.5 minutes)*

**Slide Title:** Cost-Effectiveness and Scaling in the Thai Healthcare System

**Slide Content (Bullet Points):**
*   **The Market Size:**
    *   **Primary Target (B2G/B2B):** Over 9,000 Sub-district Health Promoting Hospitals (รพ.สต.) nationwide, mobile medical/dental units, and community dental clinics.
    *   **Secondary Target:** District and provincial hospitals needing a Triage Node to reduce congestion in dental departments.
*   **Cost-Benefit Analysis:**
    *   **Cost:** Core components (Raspberry Pi, camera, touchscreen, motors) are highly affordable (Estimated BOM < 20,000 THB per unit), significantly cheaper than imported specialized medical equipment.
    *   **Benefit:** 
        *   **Health Economics:** Drastically reduces the cost of treating late-stage oral cancer (which can cost hundreds of thousands to millions of Baht per case) through early detection.
        *   **Efficiency:** Saves dentists' time, reduces waiting queues, and enhances the screening capacity of community clinics.
        *   **Social Impact:** Increases survival rates and quality of life for patients in remote areas, reducing healthcare inequality.

**Speaker Script:**
"Regarding market impact and sustainability, the Smart Oral Station has immense potential. Our primary targets are the over 9,000 community health hospitals nationwide and mobile units. Looking at the Cost-Benefit, the production cost is under 20,000 Baht, a fraction of the cost of imported equipment. 
The benefits, however, are massive. Economically, early detection saves the healthcare system hundreds of thousands of Baht per patient compared to late-stage treatment. Operationally, it reduces queues and saves dentists' valuable time. Most importantly, socially, this innovation bridges the healthcare gap, providing standard screening to remote areas and tangibly increasing survival rates."

---

## Slide 4: Ethics, Privacy & Compliance
*(Speaking Time: ~2.5 minutes)*

**Slide Title:** Safe, Transparent, and Patient-Centric AI

**Slide Content (Bullet Points):**
*   **Ethics & Data Privacy:**
    *   **Edge Computing & Data Localization:** AI processing happens entirely on the device (Raspberry Pi). No patient images or videos are sent to the Cloud or external servers, ensuring 100% data leak prevention.
    *   **PDPA Compliance:** Scan data is never linked to Personally Identifiable Information (PII) without explicit patient consent.
    *   **Clear Disclaimer (AI as an Assistant):** The system clearly displays that "AI analysis is for preliminary screening only, not a medical diagnosis." Final decisions always rest with a medical professional.
*   **Bias Mitigation:**
    *   **Diverse Training Data:** The AI model is trained on a diverse dataset of oral cavity images, covering various age groups, genders, and physical characteristics to minimize model bias.
    *   **Continuous Evaluation (Human-in-the-loop):** We implement a feedback loop where specialized dentists evaluate results to continuously fine-tune the model, minimizing False Positives and False Negatives.

**Speaker Script:**
"Finally, our highest priority is patient safety and ethics. The Smart Oral Station is designed around Edge Computing. This means all images and videos are processed locally on the machine. No data goes to the cloud, guaranteeing 100% privacy and strict compliance with the PDPA.
Furthermore, we recognize that AI is an 'assistant,' not a 'replacement' for doctors. Our system always displays a disclaimer that this is a preliminary screening. To mitigate bias, our model is trained on highly diverse datasets representing all demographics. We also utilize a human-in-the-loop system, gathering feedback from dentists to continuously improve accuracy and fairness. Thank you."