from celery import Celery
from pathlib import Path
import json, traceback
from .config import REDIS_URL, JOB_DIR, UPLOAD_DIR
from .media import probe_duration
from .pipeline import transcribe_chunks, translate_to_khmer, synthesize_khmer_voices

celery_app = Celery("khmer_dubbing", broker=REDIS_URL, backend=REDIS_URL)

@celery_app.task(bind=True)
def process_video(self, job_id: str, filename: str):
    workdir = JOB_DIR / job_id
    workdir.mkdir(parents=True, exist_ok=True)
    video = UPLOAD_DIR / filename
    status_file = workdir / "status.json"
    def status(state, **extra):
        status_file.write_text(json.dumps({"job_id": job_id, "state": state, **extra}, ensure_ascii=False), encoding="utf-8")
        self.update_state(state=state, meta=extra)
    try:
        status("transcribing")
        duration = probe_duration(video)
        if duration > 120 * 60:
            raise ValueError("Video exceeds 120-minute limit.")
        segments = transcribe_chunks(video, workdir)
        status("transcribed", segment_count=len(segments))
        translated = translate_to_khmer(segments)
        status("translated")
        synthesize_khmer_voices(translated, workdir / "khmer.wav")
        status("completed")
    except Exception as exc:
        status("needs_setup" if isinstance(exc, (NotImplementedError, RuntimeError)) else "failed",
               error=str(exc), traceback=traceback.format_exc()[-4000:])
        raise
