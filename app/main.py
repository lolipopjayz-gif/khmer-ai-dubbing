import uuid, shutil, json
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from .config import UPLOAD_DIR, JOB_DIR, MAX_VIDEO_MINUTES, MAX_UPLOAD_GB
from .media import probe_duration
from .worker import process_video

app = FastAPI(title="Khmer AI Dubbing Free API", version="0.3.0")

@app.get("/health")
def health():
    return {"ok": True, "max_video_minutes": MAX_VIDEO_MINUTES,
            "max_upload_gb": MAX_UPLOAD_GB}

@app.post("/api/jobs")
async def create_job(video: UploadFile = File(...)):
    suffix = Path(video.filename or "").suffix.lower()
    if suffix not in {".mp4", ".mov", ".m4v"}:
        raise HTTPException(400, "Upload an MP4, MOV, or M4V video.")
    job_id = str(uuid.uuid4())
    safe_name = f"{job_id}{suffix}"
    destination = UPLOAD_DIR / safe_name
    size, limit = 0, int(MAX_UPLOAD_GB * 1024**3)
    try:
        with destination.open("wb") as out:
            while True:
                chunk = await video.read(1024 * 1024)
                if not chunk: break
                size += len(chunk)
                if size > limit:
                    raise HTTPException(413, f"File exceeds {MAX_UPLOAD_GB:g} GB upload limit.")
                out.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    try:
        duration = probe_duration(destination)
    except Exception as e:
        destination.unlink(missing_ok=True)
        raise HTTPException(400, f"Could not read video metadata: {e}")
    if duration > MAX_VIDEO_MINUTES * 60:
        destination.unlink(missing_ok=True)
        raise HTTPException(413, f"Video is longer than {MAX_VIDEO_MINUTES} minutes.")
    jobdir = JOB_DIR / job_id
    jobdir.mkdir(parents=True, exist_ok=True)
    (jobdir / "status.json").write_text(json.dumps({
        "job_id": job_id, "state": "queued", "duration_seconds": round(duration, 2),
        "note": "Upload accepted. AI translation and Khmer TTS adapters must be configured."
    }, ensure_ascii=False), encoding="utf-8")
    process_video.delay(job_id, safe_name)
    return {"job_id": job_id, "state": "queued", "duration_seconds": round(duration, 2)}

@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    status = JOB_DIR / job_id / "status.json"
    if not status.exists(): raise HTTPException(404, "Job not found.")
    return JSONResponse(json.loads(status.read_text(encoding="utf-8")))
