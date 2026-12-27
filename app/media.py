import json, subprocess
from pathlib import Path

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-3000:])
    return p.stdout

def probe_duration(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=noprint_wrappers=1:nokey=1", str(path)])
    return float(out.strip())

def extract_audio(path: Path, output: Path):
    run(["ffmpeg", "-y", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000",
         "-c:a", "pcm_s16le", str(output)])

def split_audio(audio: Path, folder: Path, chunk_seconds=300):
    folder.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-y", "-i", str(audio), "-f", "segment", "-segment_time",
         str(chunk_seconds), "-reset_timestamps", "1", "-c", "copy",
         str(folder / "chunk_%04d.wav")])
    return sorted(folder.glob("chunk_*.wav"))

def mux_dub(video: Path, dubbed_audio: Path, output: Path):
    # Keep original video stream; use generated Khmer audio as the main track.
    run(["ffmpeg", "-y", "-i", str(video), "-i", str(dubbed_audio),
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
         "-b:a", "192k", "-shortest", str(output)])
