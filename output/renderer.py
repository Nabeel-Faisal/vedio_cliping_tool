"""Reel rendering: add fades to each clip then stitch into a final reel."""

from __future__ import annotations

import json
import logging
import os
import tempfile

import ffmpeg

logger = logging.getLogger(__name__)

FADE_DURATION = 0.5


def _safe_remove(path: str) -> None:
    """Delete a file silently."""
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except Exception as exc:
        logger.debug("Could not remove %s: %s", path, exc)


def add_fades(clip_path: str, output_path: str) -> str:
    """Add fade-in and fade-out to a clip and write to output_path."""
    try:
        probe    = ffmpeg.probe(clip_path)
        duration = float(probe["format"]["duration"])
    except Exception:
        duration = 10.0

    fade_out_start = max(0.0, duration - FADE_DURATION)
    vf = (
        f"fade=t=in:st=0:d={FADE_DURATION},"
        f"fade=t=out:st={fade_out_start:.3f}:d={FADE_DURATION}"
    )
    af = (
        f"afade=t=in:st=0:d={FADE_DURATION},"
        f"afade=t=out:st={fade_out_start:.3f}:d={FADE_DURATION}"
    )

    try:
        (
            ffmpeg
            .input(clip_path)
            .output(
                output_path,
                vf=vf, af=af,
                vcodec="libx264", acodec="aac",
                **{"b:a": "128k"},
                loglevel="error",
            )
            .overwrite_output()
            .run()
        )
    except ffmpeg.Error as exc:
        stderr = exc.stderr.decode() if exc.stderr else str(exc)
        logger.warning("Fade failed (%s) — using original clip", stderr)
        import shutil
        shutil.copy2(clip_path, output_path)

    return output_path


def stitch_clips(clip_paths: list[str], output_path: str) -> str:
    """Concatenate clips into a single reel using FFmpeg concat demuxer."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        for cp in clip_paths:
            f.write(f"file '{cp}'\n")
        flist = f.name

    try:
        (
            ffmpeg
            .input(flist, format="concat", safe=0)
            .output(
                output_path,
                vcodec="libx264", acodec="aac",
                **{"b:a": "128k"},
                movflags="+faststart",
                loglevel="error",
            )
            .overwrite_output()
            .run()
        )
    except ffmpeg.Error as exc:
        stderr = exc.stderr.decode() if exc.stderr else str(exc)
        raise RuntimeError(f"Stitch failed: {stderr}") from exc
    finally:
        _safe_remove(flist)

    return output_path


def _write_srt(clips_meta: list[dict], output_path: str) -> str:
    """Write an SRT file with one entry per clip (timestamp label only)."""
    lines = []
    cursor = 0.0
    for i, meta in enumerate(clips_meta, start=1):
        duration   = meta.get("duration", 10.0)
        start_tc   = _sec_to_srt(cursor)
        end_tc     = _sec_to_srt(cursor + duration)
        orig_time  = meta.get("timestamp", 0.0)
        score_pct  = int(meta.get("score", 0) * 100)
        lines += [
            str(i),
            f"{start_tc} --> {end_tc}",
            f"Highlight #{i}  |  source: {_fmt_time(orig_time)}  |  score: {score_pct}%",
            "",
        ]
        cursor += duration

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return output_path


def _sec_to_srt(s: float) -> str:
    h  = int(s // 3600)
    m  = int((s % 3600) // 60)
    sc = int(s % 60)
    ms = int((s % 1) * 1000)
    return f"{h:02d}:{m:02d}:{sc:02d},{ms:03d}"


def _fmt_time(s: float) -> str:
    m = int(s // 60)
    sc = int(s % 60)
    return f"{m}:{sc:02d}"


def render_reel(
    extracted_clips: list[dict],
    output_dir:      str,
    job_id:          str,
    clips_dir:       str,
) -> dict:
    """
    Render the final highlight reel.

    For each clip: add fade-in/out → write final highlight file.
    Then stitch all final clips into one reel.
    Intermediate files are deleted as we go.

    No voiceover. No subtitle burn. Clean original video audio only.
    """
    import shutil

    final_clips = []
    clips_meta  = []

    for item in extracted_clips:
        clip_path  = item["clip_path"]
        clip_index = item["clip_index"]
        final_path = os.path.join(clips_dir, f"{job_id}_highlight_{clip_index:03d}.mp4")

        try:
            add_fades(clip_path, final_path)
            _safe_remove(clip_path)   # raw clip no longer needed
        except Exception as exc:
            logger.error("Clip %d fades failed: %s — using raw clip", clip_index, exc)
            try:
                shutil.copy2(clip_path, final_path)
                _safe_remove(clip_path)
            except Exception:
                final_path = clip_path  # last resort

        try:
            probe         = ffmpeg.probe(final_path)
            clip_duration = float(probe["format"]["duration"])
        except Exception:
            clip_duration = 10.0

        final_clips.append(final_path)
        clips_meta.append({
            "clip_index": clip_index,
            "timestamp":  item["timestamp"],
            "score":      item["score"],
            "duration":   clip_duration,
            "clip_file":  os.path.basename(final_path),
        })

    if not final_clips:
        raise RuntimeError("No clips to stitch into reel")

    reel_path = os.path.join(output_dir, f"{job_id}_final_reel.mp4")
    srt_path  = os.path.join(output_dir, f"{job_id}_subtitles.srt")
    meta_path = os.path.join(output_dir, f"{job_id}_metadata.json")

    stitch_clips(final_clips, reel_path)
    _write_srt(clips_meta, srt_path)

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(clips_meta, f, indent=2)

    logger.info("Reel complete: %s (%d clips)", reel_path, len(final_clips))
    return {
        "reel":       reel_path,
        "srt":        srt_path,
        "metadata":   meta_path,
        "clips_meta": clips_meta,
    }
