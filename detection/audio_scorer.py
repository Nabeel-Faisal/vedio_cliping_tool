"""Audio excitement scoring — onset strength, spectral contrast, RMS, percussion."""

from __future__ import annotations

import logging
import numpy as np
import librosa

logger = logging.getLogger(__name__)

HOP_SEC = 0.25   # 250 ms resolution — 2x finer than before
SR = 22050
HOP_LENGTH = 512


def _robust_norm(arr: np.ndarray) -> np.ndarray:
    """Normalise using 1st–99th percentile so outliers don't crush the range."""
    lo, hi = np.percentile(arr, 1), np.percentile(arr, 99)
    if hi <= lo:
        return np.zeros_like(arr)
    return np.clip((arr - lo) / (hi - lo), 0.0, 1.0)


def score_audio(video_path: str) -> list[dict]:
    """
    Compute per-frame audio excitement using four complementary signals:

    1. Onset strength envelope  — detects sudden energy bursts (best single predictor)
    2. Spectral contrast        — captures tonal drama (instruments vs. voice)
    3. RMS energy               — raw loudness
    4. Percussive component RMS — isolates beats/impacts from harmonic content

    All signals are normalised with robust percentile scaling and fused into
    a single score at 0.25 s resolution.
    """
    try:
        y, sr = librosa.load(video_path, sr=SR, mono=True)
    except Exception as exc:
        logger.warning("librosa failed to load %s: %s", video_path, exc)
        return []

    if len(y) < sr:
        logger.warning("Audio shorter than 1 s in %s", video_path)
        return []

    # --- Signal 1: onset strength -------------------------------------------
    # This is the single best predictor of "something exciting just happened"
    onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=HOP_LENGTH)

    # --- Signal 2: spectral contrast -----------------------------------------
    # High contrast = strong separation between peaks/valleys in the spectrum
    stft = np.abs(librosa.stft(y, hop_length=HOP_LENGTH))
    contrast = librosa.feature.spectral_contrast(S=stft, sr=sr, n_bands=4)
    contrast_mean = np.mean(contrast, axis=0)

    # --- Signal 3: RMS energy -------------------------------------------------
    rms = librosa.feature.rms(y=y, hop_length=HOP_LENGTH)[0]

    # --- Signal 4: percussive component energy --------------------------------
    # Separate percussion from harmony; beats/impacts are highlights in most content
    try:
        y_harm, y_perc = librosa.effects.hpss(y)
        perc_rms = librosa.feature.rms(y=y_perc, hop_length=HOP_LENGTH)[0]
    except Exception:
        perc_rms = rms.copy()

    # --- Align lengths --------------------------------------------------------
    n = min(len(onset_env), len(contrast_mean), len(rms), len(perc_rms))
    onset_env = onset_env[:n]
    contrast_mean = contrast_mean[:n]
    rms = rms[:n]
    perc_rms = perc_rms[:n]

    # --- Robust normalise each signal -----------------------------------------
    onset_n   = _robust_norm(onset_env)
    contrast_n = _robust_norm(contrast_mean)
    rms_n     = _robust_norm(rms)
    perc_n    = _robust_norm(perc_rms)

    # --- Fuse ----------------------------------------------------------------
    # Onset strength gets heaviest weight — it's specifically designed for this
    combined = 0.45 * onset_n + 0.25 * perc_n + 0.20 * rms_n + 0.10 * contrast_n

    # Build time axis
    frames = np.arange(n)
    times = librosa.frames_to_time(frames, sr=sr, hop_length=HOP_LENGTH)

    scores = [
        {"time": float(t), "score": float(s)}
        for t, s in zip(times, combined)
    ]

    logger.info("Audio scoring complete: %d frames (%.2f s resolution)", n, HOP_SEC)
    return scores
