"""
YouTube audio downloader.
Strategy:
  1. pytubefix  — pure Python, no JS runtime needed (primary)
  2. yt-dlp     — fallback with webm/m4a (skips ffmpeg post-processing)
"""

import os
import tempfile
import subprocess
from pathlib import Path


# ─── Primary: pytubefix ───────────────────────────────────────────────────────

def _download_pytubefix(url: str, output_dir: str) -> str | None:
    try:
        from pytubefix import YouTube
        from pytubefix.cli import on_progress
    except ImportError:
        print("[pytubefix] Not installed, skipping.")
        return None

    try:
        yt = YouTube(url, on_progress_callback=on_progress)
        print(f"[pytubefix] Downloading: {yt.title}")

        # Get best audio-only stream
        stream = yt.streams.get_audio_only()
        if not stream:
            stream = yt.streams.filter(only_audio=True).first()
        if not stream:
            print("[pytubefix] No audio stream found.")
            return None

        out_path = stream.download(output_path=output_dir, filename="audio")
        print(f"[pytubefix] Downloaded to: {out_path}")
        return out_path

    except Exception as e:
        print(f"[pytubefix] Error: {e}")
        return None


# ─── Fallback: yt-dlp (no ffmpeg post-processing) ────────────────────────────

def _download_ytdlp(url: str, output_dir: str) -> str | None:
    output_template = os.path.join(output_dir, "audio.%(ext)s")

    # Download best audio WITHOUT converting (avoids ffprobe/ffmpeg issues)
    cmd = [
        "yt-dlp",
        "--format", "bestaudio",           # best audio, no conversion
        "--output", output_template,
        "--no-playlist",
        "--no-check-certificates",
        "--extractor-args", "youtube:player_client=web",
        url,
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        print(f"[yt-dlp stdout] {result.stdout[-500:]}")
        print(f"[yt-dlp stderr] {result.stderr[-500:]}")

        # Look for any audio file regardless of return code
        for ext in ["*.webm", "*.m4a", "*.mp4", "*.ogg", "*.opus", "*.mp3"]:
            files = list(Path(output_dir).glob(ext))
            if files:
                print(f"[yt-dlp] Found file: {files[0]}")
                return str(files[0])

        return None

    except FileNotFoundError:
        print("[yt-dlp] yt-dlp not installed.")
        return None
    except subprocess.TimeoutExpired:
        print("[yt-dlp] Timed out.")
        return None
    except Exception as e:
        print(f"[yt-dlp] Error: {e}")
        return None


# ─── Public API ──────────────────────────────────────────────────────────────

def download_youtube_audio(url: str) -> str | None:
    """
    Download audio from YouTube URL.
    Tries pytubefix first, falls back to yt-dlp.

    Returns path to audio file, or None on failure.
    """
    output_dir = tempfile.mkdtemp()

    # Try pytubefix first (no JS runtime needed)
    path = _download_pytubefix(url, output_dir)
    if path and os.path.exists(path):
        return path

    # Fallback to yt-dlp
    print("[youtube] pytubefix failed, trying yt-dlp...")
    path = _download_ytdlp(url, output_dir)
    if path and os.path.exists(path):
        return path

    return None
