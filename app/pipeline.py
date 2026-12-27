import json, os
from pathlib import Path
from .config import WHISPER_MODEL
from .media import extract_audio, split_audio

def transcribe_chunks(video_path: Path, workdir: Path):
    # Chinese ASR. First run downloads the selected Whisper model; CPU can be slow.
    from faster_whisper import WhisperModel
    model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    audio = workdir / "source.wav"
    extract_audio(video_path, audio)
    chunks = split_audio(audio, workdir / "chunks", chunk_seconds=300)
    results = []
    offset = 0.0
    for chunk in chunks:
        segments, _ = model.transcribe(str(chunk), language="zh", vad_filter=True)
        for seg in segments:
            results.append({
                "start": round(offset + seg.start, 3),
                "end": round(offset + seg.end, 3),
                "text_zh": seg.text.strip(),
                "speaker": "unknown"
            })
        # 5-minute segments; all except final chunk are full-length.
        offset += 300.0
    out = workdir / "transcript_zh.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return results

def translate_to_khmer(segments):
    # Safe placeholder: do not silently return Chinese as if it were Khmer.
    # Connect a chosen Chinese->Khmer translation model/service here.
    endpoint = os.getenv("TRANSLATION_ENDPOINT", "").strip()
    if not endpoint:
        raise RuntimeError("Translation is not configured. Set TRANSLATION_ENDPOINT to a trusted Chinese-to-Khmer service.")
    raise NotImplementedError("Translation adapter contract must be implemented for the selected provider.")

def synthesize_khmer_voices(segments, output_wav: Path):
    # Requires a Khmer-capable TTS engine and separate male/female voice models.
    command = os.getenv("KHMER_TTS_COMMAND", "").strip()
    if not command:
        raise RuntimeError("Khmer TTS is not configured. Select and install a Khmer-capable TTS voice/model first.")
    raise NotImplementedError("TTS adapter is provider-specific; no Khmer voice is bundled in this starter.")
