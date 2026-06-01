"""Combine audio, visual, face, and speech scores into precise highlight timestamps."""

from __future__ import annotations

import logging
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

logger = logging.getLogger(__name__)

# Weights per content type across all four signals
# Speech gets heavy weight for talk-heavy content; visual dominates for action content
CONTENT_WEIGHTS = {
    "sports":     {"audio": 0.28, "visual": 0.28, "face": 0.12, "speech": 0.32},
    "lecture":    {"audio": 0.15, "visual": 0.05, "face": 0.20, "speech": 0.60},
    "podcast":    {"audio": 0.12, "visual": 0.03, "face": 0.18, "speech": 0.67},
    "wedding":    {"audio": 0.15, "visual": 0.22, "face": 0.35, "speech": 0.28},
    "gaming":     {"audio": 0.22, "visual": 0.38, "face": 0.12, "speech": 0.28},
    "cooking":    {"audio": 0.18, "visual": 0.42, "face": 0.12, "speech": 0.28},
    "conference": {"audio": 0.12, "visual": 0.05, "face": 0.18, "speech": 0.65},
    "general":    {"audio": 0.22, "visual": 0.22, "face": 0.18, "speech": 0.38},
}

RESOLUTION   = 0.25   # seconds — shared time axis
MIN_GAP_SEC  = 10.0   # minimum gap between highlights
PROMINENCE   = 0.12   # how much a peak must stand out from surroundings


def _interpolate(score_list: list[dict], times: np.ndarray) -> np.ndarray:
    """Interpolate {time, score} dicts onto a shared time axis."""
    if not score_list:
        return np.zeros(len(times))
    src_t = np.array([s["time"] for s in score_list], dtype=float)
    src_s = np.array([s["score"] for s in score_list], dtype=float)
    return np.interp(times, src_t, src_s)


def find_highlights(
    audio_scores:  list[dict],
    visual_scores: list[dict],
    face_scores:   list[dict],
    speech_scores: list[dict],
    content_type:  str,
    max_highlights: int = 5,
    sensitivity:   str = "medium",
) -> list[dict]:
    """
    Fuse all four score streams and return the most distinct highlight timestamps.

    Signals used:
      - audio  : onset strength + percussion + RMS + spectral contrast
      - visual : optical flow 80th-pct + scene cut + edge density
      - face   : DeepFace emotion weights
      - speech : Whisper speech rate + excitement keywords + segment confidence

    Peak detection uses prominence (peaks must genuinely stand out locally)
    and an adaptive threshold so every video is judged on its own scale.
    """
    weights = CONTENT_WEIGHTS.get(content_type, CONTENT_WEIGHTS["general"])

    all_times = (
        [s["time"] for s in audio_scores]
        + [s["time"] for s in visual_scores]
        + [s["time"] for s in face_scores]
        + [s["time"] for s in speech_scores]
    )
    if not all_times:
        logger.warning("No score data available to combine")
        return []

    t_min = max(0.0, min(all_times))
    t_max = max(all_times)
    if t_max - t_min < 5.0:
        return []

    times = np.arange(t_min, t_max + RESOLUTION, RESOLUTION)

    a  = _interpolate(audio_scores,  times)
    v  = _interpolate(visual_scores, times)
    f  = _interpolate(face_scores,   times)
    sp = _interpolate(speech_scores, times)

    # If speech scoring returned nothing (e.g. Whisper skipped), redistribute weight
    if not speech_scores:
        total = weights["audio"] + weights["visual"] + weights["face"]
        wa = weights["audio"]  / total
        wv = weights["visual"] / total
        wf = weights["face"]   / total
        combined = wa * a + wv * v + wf * f
    else:
        combined = (
            weights["audio"]  * a  +
            weights["visual"] * v  +
            weights["face"]   * f  +
            weights["speech"] * sp
        )

    # Dual-pass smoothing: fine pass preserves sharp peaks, coarse pass for baseline
    fine   = gaussian_filter1d(combined, sigma=1.5)
    coarse = gaussian_filter1d(combined, sigma=8.0)

    # Local-contrast: subtract baseline so slow-rising plateaus don't dominate
    contrasted = fine - 0.45 * coarse
    lo, hi = contrasted.min(), contrasted.max()
    signal = np.clip((contrasted - lo) / (hi - lo), 0.0, 1.0) if hi > lo else fine

    # Adaptive threshold from signal statistics
    k_map = {"low": 0.30, "medium": 0.60, "high": 0.90}
    k = k_map.get(sensitivity, 0.60)
    threshold = float(np.mean(signal) + k * np.std(signal))
    threshold = max(0.28, min(threshold, 0.82))

    min_dist = max(1, int(MIN_GAP_SEC / RESOLUTION))

    peaks, _ = find_peaks(signal, height=threshold, distance=min_dist, prominence=PROMINENCE)

    # Relax threshold progressively if nothing found
    if len(peaks) == 0:
        for relax in [0.70, 0.50, 0.30]:
            peaks, _ = find_peaks(
                signal,
                height=threshold * relax,
                distance=min_dist,
                prominence=PROMINENCE * relax,
            )
            if len(peaks) > 0:
                break

    highlights = []
    snap_r = int(1.0 / RESOLUTION)
    for idx in peaks:
        lo_i = max(0, idx - snap_r)
        hi_i = min(len(signal) - 1, idx + snap_r)
        best_i = lo_i + int(np.argmax(signal[lo_i:hi_i + 1]))
        highlights.append({
            "time":  float(times[best_i]),
            "score": float(signal[best_i]),
        })

    highlights.sort(key=lambda x: x["score"], reverse=True)
    top = highlights[:max_highlights]

    logger.info(
        "Highlights: %d found | content=%s sens=%s threshold=%.2f speech=%s",
        len(top), content_type, sensitivity, threshold,
        "yes" if speech_scores else "no",
    )
    return top
