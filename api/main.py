"""FastAPI application — REST API for the Universal Video Highlight Generator."""

import asyncio
import logging
import os
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CLIPS_DIR = BASE_DIR / "output_files" / "clips"
AUDIO_DIR = BASE_DIR / "output_files" / "audio"
REELS_DIR = BASE_DIR / "output_files" / "reels"

for d in (DATA_DIR, CLIPS_DIR, AUDIO_DIR, REELS_DIR):
    d.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="Universal Video Highlight Generator",
    description="AI-powered highlight reel creation for any video content.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

jobs: dict[str, dict] = {}

CONTENT_TYPES = {"sports", "lecture", "podcast", "wedding", "gaming", "cooking", "conference", "general"}
SENSITIVITY_OPTS = {"low", "medium", "high"}


@app.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    """
    Accept a video file upload and return a job_id.

    Saves the file to the data/ directory under a unique name.
    """
    job_id = str(uuid.uuid4())[:8]
    ext = Path(file.filename or "video.mp4").suffix.lower()
    safe_name = f"{job_id}{ext}"
    dest = DATA_DIR / safe_name

    content = await file.read()
    dest.write_bytes(content)

    jobs[job_id] = {
        "job_id": job_id,
        "status": "uploaded",
        "progress": 0,
        "stage": "Uploaded",
        "message": f"File saved ({len(content) // 1024} KB)",
        "video_path": str(dest),
        "source_type": "upload",
        "filename": file.filename,
    }
    logger.info("Uploaded %s → job %s", file.filename, job_id)
    return {"job_id": job_id, "filename": file.filename, "size_bytes": len(content)}


@app.post("/upload-url")
async def upload_url(url: str = Form(...)):
    """
    Accept a YouTube/online video URL and download it.

    Returns a job_id once the download completes.
    """
    job_id = str(uuid.uuid4())[:8]
    jobs[job_id] = {
        "job_id": job_id,
        "status": "downloading",
        "progress": 0,
        "stage": "Downloading",
        "message": "Fetching video from URL…",
        "source_type": "url",
        "url": url,
    }

    try:
        from ingestion.loader import download_youtube
        loop = asyncio.get_event_loop()
        video_path = await loop.run_in_executor(
            None, lambda: download_youtube(url, str(DATA_DIR), job_id)
        )
        jobs[job_id]["video_path"] = video_path
        jobs[job_id]["status"] = "uploaded"
        jobs[job_id]["stage"] = "Downloaded"
        jobs[job_id]["message"] = "Video downloaded successfully"
        logger.info("Downloaded URL → job %s: %s", job_id, video_path)
    except Exception as exc:
        logger.error("Download failed for job %s: %s", job_id, exc)
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["message"] = str(exc)
        raise HTTPException(status_code=422, detail=str(exc))

    return {"job_id": job_id, "message": "Video downloaded successfully"}


@app.post("/process")
async def process_video(
    background_tasks: BackgroundTasks,
    job_id: str = Form(...),
    content_type: str = Form("general"),
    max_highlights: int = Form(5),
    sensitivity: str = Form("medium"),
):
    """
    Start the highlight-generation pipeline for a previously uploaded job.

    Runs as a background task; poll /status/{job_id} for progress.
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    if jobs[job_id].get("status") == "processing":
        raise HTTPException(status_code=409, detail="Job already processing")

    if content_type not in CONTENT_TYPES:
        content_type = "general"
    if sensitivity not in SENSITIVITY_OPTS:
        sensitivity = "medium"
    max_highlights = max(1, min(10, max_highlights))

    video_path = jobs[job_id].get("video_path")
    if not video_path or not os.path.exists(video_path):
        raise HTTPException(status_code=422, detail="Video file not found for this job")

    jobs[job_id].update({
        "content_type": content_type,
        "max_highlights": max_highlights,
        "sensitivity": sensitivity,
    })

    from api.pipeline import run_pipeline
    background_tasks.add_task(
        run_pipeline, jobs, job_id, video_path, content_type, max_highlights, sensitivity
    )

    logger.info("Started pipeline for job %s (%s, max=%d, sens=%s)", job_id, content_type, max_highlights, sensitivity)
    return {"job_id": job_id, "status": "processing", "message": "Pipeline started"}


@app.get("/status/{job_id}")
async def get_status(job_id: str):
    """Return current status, progress, stage, and message for a job."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    job = jobs[job_id]
    return {
        "job_id": job_id,
        "status": job.get("status"),
        "progress": job.get("progress", 0),
        "stage": job.get("stage", ""),
        "message": job.get("message", ""),
    }


@app.get("/clips/{job_id}")
async def get_clips(job_id: str):
    """Return clip metadata and preview URLs for a completed job."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    job = jobs[job_id]
    if job.get("status") != "completed":
        raise HTTPException(status_code=409, detail="Job not yet completed")

    clips = job.get("clips_meta", [])
    for clip in clips:
        clip["preview_url"] = f"/clip-preview/{job_id}/{clip['clip_index']}"
    return {"job_id": job_id, "clips": clips}


@app.get("/download/{job_id}/{file_type}")
async def download_file(job_id: str, file_type: str):
    """
    Serve the final reel, subtitles, or metadata file.

    file_type: 'reel' | 'srt' | 'metadata'
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    job = jobs[job_id]
    if job.get("status") != "completed":
        raise HTTPException(status_code=409, detail="Job not yet completed")

    path_map = {
        "reel": job.get("reel_path"),
        "srt": job.get("srt_path"),
        "metadata": job.get("metadata_path"),
    }
    path = path_map.get(file_type)
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail=f"{file_type} file not found")

    media_types = {
        "reel": "video/mp4",
        "srt": "text/plain",
        "metadata": "application/json",
    }
    return FileResponse(
        path,
        media_type=media_types.get(file_type, "application/octet-stream"),
        filename=os.path.basename(path),
    )


@app.get("/clip-preview/{job_id}/{clip_index}")
async def clip_preview(job_id: str, clip_index: int):
    """Serve an individual highlight clip video file."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    job = jobs[job_id]

    clips = job.get("clips_meta", [])
    for clip in clips:
        if clip["clip_index"] == clip_index:
            filename = clip.get("clip_file", "")
            path = CLIPS_DIR / filename
            if path.exists():
                return FileResponse(str(path), media_type="video/mp4")

    # Try both old and new naming conventions
    for candidate in [
        CLIPS_DIR / f"{job_id}_highlight_{clip_index:03d}.mp4",
        CLIPS_DIR / f"{job_id}_faded_{clip_index:03d}.mp4",
        CLIPS_DIR / f"{job_id}_clip_{clip_index:03d}.mp4",
    ]:
        if candidate.exists():
            return FileResponse(str(candidate), media_type="video/mp4")

    raise HTTPException(status_code=404, detail="Clip not found")


@app.get("/jobs")
async def list_jobs():
    """Return summary of all jobs (for debugging)."""
    return {
        jid: {
            "status": j.get("status"),
            "progress": j.get("progress"),
            "content_type": j.get("content_type"),
        }
        for jid, j in jobs.items()
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "version": "1.0.0"}
