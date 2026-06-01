"""Face and emotion scoring using DeepFace."""

from __future__ import annotations

import logging
import cv2

logger = logging.getLogger(__name__)

EMOTION_WEIGHTS = {
    "surprise": 1.0,
    "happy": 0.8,
    "fear": 0.7,
    "angry": 0.6,
    "disgust": 0.4,
    "sad": 0.3,
    "neutral": 0.05,
}

SAMPLE_FPS = 1


def score_faces(video_path: str) -> list[dict]:
    """
    Sample one frame per second, detect emotions via DeepFace.

    Returns a list of {'time': float, 'score': float} dicts normalised to [0, 1].
    Frames where DeepFace fails are silently skipped.
    """
    try:
        from deepface import DeepFace
    except ImportError:
        logger.warning("DeepFace not available; skipping face scoring")
        return []

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        logger.error("Cannot open video for face scoring: %s", video_path)
        return []

    native_fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    frame_skip = max(1, int(native_fps / SAMPLE_FPS))

    raw = []
    frame_idx = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % frame_skip != 0:
            frame_idx += 1
            continue

        t = frame_idx / native_fps

        try:
            analyses = DeepFace.analyze(
                frame,
                actions=["emotion"],
                enforce_detection=False,
                silent=True,
            )
            if not isinstance(analyses, list):
                analyses = [analyses]

            frame_score = 0.0
            for face in analyses:
                emotions = face.get("emotion", {})
                weighted = sum(
                    EMOTION_WEIGHTS.get(emo, 0.0) * (conf / 100.0)
                    for emo, conf in emotions.items()
                )
                frame_score = max(frame_score, weighted)

            raw.append({"time": t, "score": frame_score})

        except Exception as exc:
            logger.debug("DeepFace skipped frame %.1fs: %s", t, exc)

        frame_idx += 1

    cap.release()

    if not raw:
        return []

    scores = [r["score"] for r in raw]
    mn, mx = min(scores), max(scores)
    if mx == mn:
        for r in raw:
            r["score"] = 0.5
    else:
        for r in raw:
            r["score"] = (r["score"] - mn) / (mx - mn)

    logger.info("Face scoring complete: %d frames analysed", len(raw))
    return raw
