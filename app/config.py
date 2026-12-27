import os
from pathlib import Path

DATA_DIR = Path(os.getenv("DATA_DIR", "./data")).resolve()
UPLOAD_DIR = DATA_DIR / "uploads"
JOB_DIR = DATA_DIR / "jobs"
MAX_VIDEO_MINUTES = int(os.getenv("MAX_VIDEO_MINUTES", "120"))
MAX_UPLOAD_GB = float(os.getenv("MAX_UPLOAD_GB", "8"))
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

for directory in (UPLOAD_DIR, JOB_DIR):
    directory.mkdir(parents=True, exist_ok=True)
