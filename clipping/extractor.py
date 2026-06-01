"""Clip extraction using FFmpeg."""

import os
import logging
import ffmpeg

logger = logging.getLogger(__name__)

MIN_CLIP_DURATION = 15.0  # seconds — hard minimum regardless of buffers

BUFFERS = {
    "sports":     {"before": 5,  "after": 10},   # 15 s
    "lecture":    {"before": 12, "after": 10},   # 22 s
    "conference": {"before": 12, "after": 10},   # 22 s
    "gaming":     {"before": 5,  "after": 10},   # 15 s
    "wedding":    {"before": 7,  "after": 10},   # 17 s
    "podcast":    {"before": 7,  "after": 10},   # 17 s
    "cooking":    {"before": 5,  "after": 10},   # 15 s
    "general":    {"before": 7,  "after": 10},   # 17 s
}


def extract_clip(
    video_path: str,
    timestamp: float,
    content_type: str,
    output_dir: str,
    clip_index: int,
    job_id: str,
) -> str:
    """
    Cut a single highlight clip around a timestamp using FFmpeg.

    Uses content-type-specific before/after buffers. Clamps to video bounds.
    Returns the path of the saved clip.
    """
    buf = BUFFERS.get(content_type, BUFFERS["general"])
    before = buf["before"]
    after = buf["after"]

    cap_check = __import__("cv2").VideoCapture(video_path)
    fps = cap_check.get(__import__("cv2").CAP_PROP_FPS) or 25.0
    total_frames = cap_check.get(__import__("cv2").CAP_PROP_FRAME_COUNT)
    cap_check.release()
    duration = total_frames / fps

    start = max(0.0, timestamp - before)
    end   = min(duration, timestamp + after)

    # Enforce hard minimum: expand end first, then push start back if needed
    if end - start < MIN_CLIP_DURATION:
        end   = min(duration, start + MIN_CLIP_DURATION)
        start = max(0.0, end - MIN_CLIP_DURATION)

    clip_duration = end - start

    if clip_duration <= 0:
        raise ValueError(f"Clip duration {clip_duration}s is invalid for timestamp {timestamp}")

    out_filename = f"{job_id}_clip_{clip_index:03d}.mp4"
    out_path = os.path.join(output_dir, out_filename)

    try:
        (
            ffmpeg
            .input(video_path, ss=start, t=clip_duration)
            .output(
                out_path,
                vcodec="libx264",
                acodec="aac",
                **{"b:a": "128k"},
                movflags="+faststart",
                loglevel="error",
            )
            .overwrite_output()
            .run()
        )
    except ffmpeg.Error as exc:
        stderr = exc.stderr.decode() if exc.stderr else str(exc)
        logger.error("FFmpeg error extracting clip %d: %s", clip_index, stderr)
        raise RuntimeError(f"FFmpeg failed for clip {clip_index}: {stderr}") from exc

    logger.info("Extracted clip %d → %s (%.1fs–%.1fs)", clip_index, out_path, start, end)
    return out_path
