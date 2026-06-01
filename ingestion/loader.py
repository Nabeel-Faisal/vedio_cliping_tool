"""Video ingestion and loading utilities."""

import os
import logging
import cv2
import yt_dlp

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}


def save_upload(file_bytes: bytes, filename: str, data_dir: str) -> str:
    """Save an uploaded video file to disk and return its path."""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported video format: {ext}. Supported: {SUPPORTED_EXTENSIONS}")

    safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)
    dest = os.path.join(data_dir, safe_name)

    with open(dest, "wb") as f:
        f.write(file_bytes)

    logger.info("Saved upload to %s (%d bytes)", dest, len(file_bytes))
    return dest


def download_youtube(url: str, data_dir: str, job_id: str) -> str:
    """Download a YouTube (or yt-dlp-compatible) video and return its local path."""
    output_template = os.path.join(data_dir, f"{job_id}_%(title)s.%(ext)s")

    # YouTube increasingly blocks bot requests; try multiple player clients in order.
    CLIENT_CHAINS = [
        ["tv_embedded", "web"],
        ["mweb"],
        ["android"],
        ["ios"],
    ]

    common_opts = {
        "outtmpl": output_template,
        "quiet": True,
        "no_warnings": True,
        "merge_output_format": "mp4",
        "nocheckcertificate": True,
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        },
    }

    last_error = None
    for clients in CLIENT_CHAINS:
        ydl_opts = {
            **common_opts,
            "format": "bestvideo[ext=mp4][height<=720]+bestaudio[ext=m4a]/best[ext=mp4][height<=720]/best",
            "extractor_args": {"youtube": {"player_client": clients}},
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)

            if not os.path.exists(filename):
                base = os.path.splitext(filename)[0]
                for ext in SUPPORTED_EXTENSIONS:
                    candidate = base + ext
                    if os.path.exists(candidate):
                        filename = candidate
                        break

            logger.info("Downloaded via clients=%s → %s", clients, filename)
            return filename

        except Exception as exc:
            logger.warning("Download attempt with clients=%s failed: %s", clients, exc)
            last_error = exc

    raise RuntimeError(
        f"Could not download video after trying all methods. "
        f"Last error: {last_error}. "
        f"Try downloading the video manually and uploading the file instead."
    )


def get_video_duration(video_path: str) -> float:
    """Return video duration in seconds using OpenCV."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()

    duration = frame_count / fps
    logger.info("Video duration: %.2f seconds", duration)
    return duration


def get_video_info(video_path: str) -> dict:
    """Return basic video metadata as a dict."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()

    return {
        "path": video_path,
        "fps": fps,
        "frame_count": int(frame_count),
        "duration": frame_count / fps,
        "width": width,
        "height": height,
    }
