"""Visual excitement scoring — optical flow, scene cuts, edge density."""

from __future__ import annotations

import logging
import cv2
import numpy as np

logger = logging.getLogger(__name__)

SAMPLE_FPS = 5          # 5 fps gives better temporal resolution than 3
FLOW_PERCENTILE = 80    # 80th-percentile captures peak motion, not background blur


def score_visual(video_path: str) -> list[dict]:
    """
    Sample frames at SAMPLE_FPS and compute three visual excitement signals:

    1. Optical flow 80th-percentile — captures sudden burst motion, not just avg
    2. Scene-cut magnitude           — chi-square histogram difference detects cuts
    3. Edge density delta            — Canny edge count change detects composition shifts

    Returns a list of {'time': float, 'score': float} dicts normalised to [0, 1].
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        logger.error("Cannot open video for visual scoring: %s", video_path)
        return []

    native_fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    frame_skip = max(1, int(round(native_fps / SAMPLE_FPS)))

    prev_gray = None
    prev_hist = None
    prev_edges = 0.0
    results = []
    frame_idx = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % frame_skip != 0:
            frame_idx += 1
            continue

        t = frame_idx / native_fps

        # Resize to fixed width for speed consistency across resolutions
        h, w = frame.shape[:2]
        if w > 640:
            scale = 640 / w
            frame = cv2.resize(frame, (640, int(h * scale)))

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # --- Signal 1: Optical flow 80th percentile --------------------------
        flow_score = 0.0
        if prev_gray is not None and prev_gray.shape == gray.shape:
            flow = cv2.calcOpticalFlowFarneback(
                prev_gray, gray, None,
                pyr_scale=0.5, levels=3, winsize=21,
                iterations=3, poly_n=7, poly_sigma=1.5, flags=0
            )
            magnitude = np.sqrt(flow[..., 0] ** 2 + flow[..., 1] ** 2)
            flow_score = float(np.percentile(magnitude, FLOW_PERCENTILE))

        # --- Signal 2: Scene cut (histogram chi-square) ----------------------
        hist = cv2.calcHist([gray], [0], None, [64], [0, 256])
        cv2.normalize(hist, hist)
        hist = hist.flatten()
        hist_score = 0.0
        if prev_hist is not None and len(prev_hist) == len(hist):
            hist_score = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CHISQR))

        # --- Signal 3: Edge density change -----------------------------------
        edges = cv2.Canny(gray, threshold1=50, threshold2=150)
        edge_density = float(np.mean(edges > 0))
        edge_delta = abs(edge_density - prev_edges)
        prev_edges = edge_density

        results.append({
            "time": t,
            "flow": flow_score,
            "hist": hist_score,
            "edge": edge_delta,
        })

        prev_gray = gray
        prev_hist = hist
        frame_idx += 1

    cap.release()

    if not results:
        return []

    def _robust_norm(key: str) -> list[float]:
        vals = np.array([r[key] for r in results], dtype=float)
        lo, hi = np.percentile(vals, 1), np.percentile(vals, 99)
        if hi <= lo:
            return [0.0] * len(vals)
        normed = np.clip((vals - lo) / (hi - lo), 0.0, 1.0)
        return normed.tolist()

    flow_n = _robust_norm("flow")
    hist_n = _robust_norm("hist")
    edge_n = _robust_norm("edge")

    scores = []
    for i, r in enumerate(results):
        # Flow dominates; scene-cut and edge add sharpness to transients
        score = 0.60 * flow_n[i] + 0.25 * hist_n[i] + 0.15 * edge_n[i]
        scores.append({"time": r["time"], "score": float(score)})

    logger.info("Visual scoring complete: %d frames @ %d fps", len(scores), SAMPLE_FPS)
    return scores
