"""
Transcription module
  - English → OpenAI Whisper (local, free)
  - Hindi / Hinglish → Sarvam AI API
Handles: mp3, mp4, wav, m4a, ogg, webm, opus — converts if needed.
"""

import os
import tempfile
import subprocess
import requests
from pathlib import Path


# ─── Audio conversion ─────────────────────────────────────────────────────────

def _convert_to_wav(audio_path: str) -> str:
    """Convert any audio/video file to 16kHz mono WAV using ffmpeg."""
    out_path = tempfile.mktemp(suffix=".wav")
    cmd = [
        "ffmpeg", "-y",
        "-i", audio_path,
        "-ar", "16000",
        "-ac", "1",
        "-c:a", "pcm_s16le",
        out_path,
        "-loglevel", "error"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0 or not os.path.exists(out_path):
        print(f"[ffmpeg] Conversion failed: {result.stderr}")
        return audio_path   # use original as-is
    return out_path


def _needs_conversion(audio_path: str) -> bool:
    """Return True if the file is not a standard WAV Whisper can read cleanly."""
    ext = Path(audio_path).suffix.lower()
    return ext not in [".wav", ".mp3", ".m4a"]


# ─── English via Whisper ──────────────────────────────────────────────────────

def _transcribe_whisper(audio_path: str) -> str:
    try:
        import whisper
    except ImportError:
        raise ImportError("openai-whisper not installed. Run: pip install openai-whisper")

    # Convert webm/opus/ogg to wav first so Whisper can read them
    if _needs_conversion(audio_path):
        print(f"[Whisper] Converting {Path(audio_path).suffix} → WAV...")
        audio_path = _convert_to_wav(audio_path)

    print(f"[Whisper] Loading model, transcribing: {audio_path}")
    model = whisper.load_model("base")
    result = model.transcribe(audio_path, language="en", verbose=False)
    return result["text"].strip()


# ─── Hindi / Hinglish via Sarvam AI ──────────────────────────────────────────

def _transcribe_sarvam(audio_path: str) -> str:
    api_key = os.environ.get("SARVAM_API_KEY", "")
    if not api_key:
        raise ValueError("SARVAM_API_KEY environment variable not set.")

    # Sarvam works best with WAV
    wav_path = _convert_to_wav(audio_path)

    url = "https://api.sarvam.ai/speech-to-text"
    headers = {"api-subscription-key": api_key}

    with open(wav_path, "rb") as f:
        files = {"file": (Path(wav_path).name, f, "audio/wav")}
        data = {
            "language_code": "hi-IN",
            "model": "saarika:v2",
            "with_timestamps": False,
        }
        response = requests.post(url, headers=headers, files=files, data=data, timeout=120)

    if response.status_code != 200:
        raise RuntimeError(f"Sarvam API error {response.status_code}: {response.text}")

    return response.json().get("transcript", "").strip()


# ─── Public API ──────────────────────────────────────────────────────────────

def transcribe_audio(audio_path: str, language: str = "english") -> str:
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    if language == "hindi":
        return _transcribe_sarvam(audio_path)
    else:
        return _transcribe_whisper(audio_path)
