"""
=============================================================
  Smart Oral Station - Configuration
  แก้ไข URL และ API Key ได้ที่ไฟล์นี้
=============================================================
"""
import os

# ─── Cloud API Configuration ───────────────────────────────
# สามารถแก้ไขได้ที่นี่ หรือตั้งค่าผ่าน Environment Variables
#
#   export CLOUD_API_URL="https://your-new-url/predict"
#   export CLOUD_API_KEY="your-new-api-key"
#
CLOUD_API_URL = os.environ.get(
    "CLOUD_API_URL",
    "https://predict-69e09e1105bbaeed652d-dproatj77a-as.a.run.app/predict"
)

CLOUD_API_KEY = os.environ.get(
    "CLOUD_API_KEY",
    "ul_0fd5ac8b3d35fd1992e4618c92b504b78e4cb187"
)

# ─── Detection Settings ────────────────────────────────────
CONFIDENCE_THRESHOLD = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.25"))
IOU_THRESHOLD = float(os.environ.get("IOU_THRESHOLD", "0.7"))
INPUT_SIZE = int(os.environ.get("INPUT_SIZE", "640"))

# ─── Model Settings ────────────────────────────────────────
MODEL_PATH = os.environ.get("MODEL_PATH", "models/best.pt")
USE_CLOUD_API = os.environ.get("USE_CLOUD_API", "false").lower() == "true"

# ─── Feature Flags ─────────────────────────────────────────
USE_QUALITY_BRIDGE = os.environ.get("USE_QUALITY_BRIDGE", "true").lower() == "true"
USE_PREPROCESSING = os.environ.get("USE_PREPROCESSING", "true").lower() == "true"
