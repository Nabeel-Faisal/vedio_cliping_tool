"""Background pipeline — orchestrates all processing stages."""

from __future__ import annotations

import asyncio
import logging
import os
import traceback

logger = logging.getLogger(__name__)

BASE_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR  = os.path.join(BASE_DIR, "data")
CLIPS_DIR = os.path.join(BASE_DIR, "output_files", "clips")
AUDIO_DIR = os.path.join(BASE_DIR, "output_files", "audio")
REELS_DIR = os.path.join(BASE_DIR, "output_files", "reels")


def _update(jobs: dict, job_id: str, progress: int, stage: str, message: str = "") -> None:
    """Update job state dict in place."""
    if job_id in jobs:
        jobs[job_id]["progress"] = progress
        jobs[job_id]["stage"]    = stage
        jobs[job_id]["message"]  = message
    logger.info("[%s] %d%% — %s  %s", job_id, progress, stage, message)


async def run_pipeline(
    jobs:          dict,
    job_id:        str,
    video_path:    str,
    content_type:  str,
    max_highlights: int,
    sensitivity:   str,
) -> None:
    """
    Run the full highlight-generation pipeline for one job.

    Stages:
      1. Load video & validate (min 15 s)
      2. Audio excitement scoring (onset, RMS, percussion, spectral contrast)
      3. Speech transcription via Whisper (speech rate + keywords)
      4. Visual motion scoring (optical flow, scene cuts, edge density)
      5. Face/emotion scoring via DeepFace
      6. Highlight selection (fused score with prominence-based peaks)
      7. Clip extraction via FFmpeg
      8. Reel rendering (fades + stitch — no commentary, no voiceover)
    """
    loop = asyncio.get_event_loop()

    try:
        jobs[job_id]["status"] = "processing"

        # ── 1. Load video ─────────────────────────────────────────────────────
        _update(jobs, job_id, 5, "Loading video", "Reading video metadata…")
        from ingestion.loader import get_video_info
        info = await loop.run_in_executor(None, get_video_info, video_path)
        duration = info["duration"]

        if duration < 15.0:
            raise RuntimeError(
                f"Video is too short ({duration:.1f} s). "
                "Please upload a video that is at least 15 seconds long."
            )

        jobs[job_id]["video_info"] = info
        _update(jobs, job_id, 10, "Video loaded", f"Duration: {duration:.1f} s")

        # ── 2. Audio scoring ──────────────────────────────────────────────────
        _update(jobs, job_id, 11, "Analysing audio", "Onset strength · RMS · percussion…")
        from detection.audio_scorer import score_audio
        audio_scores = await loop.run_in_executor(None, score_audio, video_path)
        _update(jobs, job_id, 22, "Audio analysed", f"{len(audio_scores)} windows")

        # ── 3. Speech transcription (Whisper) ─────────────────────────────────
        _update(jobs, job_id, 23, "Transcribing speech",
                "Whisper is reading the video — this takes a minute…")
        from detection.speech_scorer import score_speech
        speech_scores = await loop.run_in_executor(
            None, lambda: score_speech(video_path, content_type)
        )
        _update(jobs, job_id, 42, "Speech analysed",
                f"{len(speech_scores)} windows" if speech_scores else "No speech detected")

        # ── 4. Visual scoring ─────────────────────────────────────────────────
        _update(jobs, job_id, 43, "Analysing motion", "Optical flow · scene cuts · edges…")
        from detection.visual_scorer import score_visual
        visual_scores = await loop.run_in_executor(None, score_visual, video_path)
        _update(jobs, job_id, 57, "Visual motion analysed", f"{len(visual_scores)} frames")

        # ── 5. Face/emotion scoring ───────────────────────────────────────────
        _update(jobs, job_id, 58, "Detecting emotions", "Face analysis…")
        from detection.face_scorer import score_faces
        face_scores = await loop.run_in_executor(None, score_faces, video_path)
        _update(jobs, job_id, 68, "Emotions analysed", f"{len(face_scores)} frames")

        # ── 6. Highlight selection ─────────────────────────────────────────────
        _update(jobs, job_id, 69, "Selecting highlights", "Fusing all signals…")
        from detection.combiner import find_highlights
        highlights = await loop.run_in_executor(
            None,
            lambda: find_highlights(
                audio_scores, visual_scores, face_scores, speech_scores,
                content_type, max_highlights, sensitivity,
            )
        )
        if not highlights:
            raise RuntimeError(
                "No highlights detected. Try 'Low' sensitivity or a longer video."
            )
        _update(jobs, job_id, 75, "Highlights selected", f"{len(highlights)} moments")

        # ── 7. Clip extraction ────────────────────────────────────────────────
        _update(jobs, job_id, 76, "Extracting clips", "Cutting video segments…")
        from clipping.extractor import extract_clip
        extracted = []
        for i, hl in enumerate(highlights):
            clip_path = await loop.run_in_executor(
                None,
                lambda idx=i, ts=hl["time"]: extract_clip(
                    video_path, ts, content_type, CLIPS_DIR, idx, job_id
                )
            )
            extracted.append({**hl, "clip_path": clip_path, "clip_index": i})
        _update(jobs, job_id, 88, "Clips extracted", f"{len(extracted)} clips ready")

        # ── 8. Render reel ────────────────────────────────────────────────────
        _update(jobs, job_id, 89, "Rendering reel", "Adding fades and stitching…")
        from output.renderer import render_reel
        result = await loop.run_in_executor(
            None,
            lambda: render_reel(extracted, REELS_DIR, job_id, CLIPS_DIR)
        )

        jobs[job_id].update({
            "status":        "completed",
            "progress":      100,
            "stage":         "Done",
            "message":       "Your highlights are ready!",
            "reel_path":     result["reel"],
            "srt_path":      result["srt"],
            "metadata_path": result["metadata"],
            "clips_meta":    result["clips_meta"],
        })
        logger.info("[%s] Pipeline complete", job_id)

    except Exception as exc:
        logger.error("[%s] Pipeline failed: %s\n%s", job_id, exc, traceback.format_exc())
        jobs[job_id].update({
            "status":  "failed",
            "message": str(exc),
            "stage":   "Error",
        })
    finally:
        _cleanup(video_path)


def _cleanup(video_path: str) -> None:
    """Remove source video from data/ after processing."""
    try:
        if os.path.exists(video_path):
            os.remove(video_path)
    except Exception as exc:
        logger.warning("Cleanup failed for %s: %s", video_path, exc)
