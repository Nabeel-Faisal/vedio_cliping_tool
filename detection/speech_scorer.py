"""Speech-based highlight scoring using OpenAI Whisper."""

from __future__ import annotations

import logging
import numpy as np

logger = logging.getLogger(__name__)

# Excitement keywords per content type — Whisper gives us real words so we can match them
KEYWORDS: dict[str, set[str]] = {
    "sports": {
        "goal", "score", "incredible", "amazing", "unbelievable", "penalty",
        "champion", "comeback", "magnificent", "brilliant", "saves", "miss",
        "win", "lost", "foul", "red", "card", "overtime", "final", "record",
        "wow", "oh", "no", "yes", "unstoppable", "perfect", "shot", "strike",
    },
    "lecture": {
        "important", "key", "remember", "crucial", "fundamental", "essential",
        "breakthrough", "discover", "prove", "demonstrate", "critical", "note",
        "understand", "significant", "main", "point", "conclusion", "result",
        "therefore", "because", "however", "finally", "summary",
    },
    "podcast": {
        "interesting", "fascinating", "amazing", "incredible", "never", "always",
        "exactly", "absolutely", "definitely", "honestly", "seriously", "actually",
        "surprising", "shocking", "unbelievable", "wild", "crazy", "insane",
        "truth", "secret", "reveal", "confess",
    },
    "wedding": {
        "love", "forever", "beautiful", "promise", "heart", "joy", "happy",
        "tears", "family", "together", "always", "vow", "cherish", "honor",
        "husband", "wife", "rings", "kiss", "emotional", "blessing",
    },
    "gaming": {
        "kill", "win", "lost", "clutch", "incredible", "insane", "unbelievable",
        "perfect", "score", "destroy", "eliminated", "champion", "ultimate",
        "combo", "streak", "flawless", "victory", "defeat", "epic",
    },
    "cooking": {
        "perfect", "delicious", "amazing", "secret", "technique", "important",
        "careful", "crispy", "golden", "beautiful", "taste", "flavor", "texture",
        "mistake", "trick", "tip", "never", "always", "key",
    },
    "conference": {
        "announce", "launch", "reveal", "breakthrough", "innovation", "important",
        "significant", "excited", "proud", "introduce", "new", "first", "world",
        "billion", "million", "growth", "future", "vision", "mission",
    },
    "general": {
        "wow", "amazing", "incredible", "unbelievable", "exciting", "important",
        "key", "never", "always", "best", "worst", "first", "last", "perfect",
        "terrible", "brilliant", "shocking",
    },
}

_model_cache: dict[str, object] = {}


def _load_model(size: str = "base"):
    """Load and cache the Whisper model."""
    if size not in _model_cache:
        import whisper
        logger.info("Loading Whisper '%s' model (first run downloads ~%s)…",
                    size, {"tiny": "39 MB", "base": "145 MB"}.get(size, "?"))
        _model_cache[size] = whisper.load_model(size, device="cpu")
        logger.info("Whisper model loaded")
    return _model_cache[size]


def score_speech(video_path: str, content_type: str = "general") -> list[dict]:
    """
    Transcribe the video with Whisper and return per-window excitement scores.

    Three signals are extracted from the transcript:
      1. Speech rate (words/sec)  — fast/dense speech indicates excitement
      2. Keyword presence          — content-specific excitement words
      3. Segment confidence        — clear, emphatic speech scores higher

    Returns a list of {'time': float, 'score': float} at 0.5 s resolution.
    Silently returns [] if Whisper is unavailable or transcription fails.
    """
    try:
        import whisper
    except ImportError:
        logger.warning("openai-whisper not installed — speech scoring skipped")
        return []

    try:
        model = _load_model("base")
        result = model.transcribe(
            video_path,
            word_timestamps=True,
            fp16=False,          # CPU-safe
            verbose=False,
            condition_on_previous_text=False,
        )
    except Exception as exc:
        logger.warning("Whisper transcription failed for %s: %s", video_path, exc)
        return []

    segments = result.get("segments", [])
    if not segments:
        logger.info("Whisper found no speech segments in %s", video_path)
        return []

    max_time = max(s["end"] for s in segments)
    keywords = KEYWORDS.get(content_type, KEYWORDS["general"])

    RESOLUTION = 0.5
    n_bins = int(max_time / RESOLUTION) + 2
    word_counts   = np.zeros(n_bins)
    keyword_hits  = np.zeros(n_bins)
    confidence    = np.zeros(n_bins)
    segment_count = np.zeros(n_bins)

    for seg in segments:
        seg_no_speech = seg.get("no_speech_prob", 0.5)
        seg_conf = 1.0 - seg_no_speech

        # Mark confidence over all bins that overlap this segment
        i_start = max(0, int(seg["start"] / RESOLUTION))
        i_end   = min(n_bins - 1, int(seg["end"]   / RESOLUTION) + 1)
        for i in range(i_start, i_end + 1):
            confidence[i]    += seg_conf
            segment_count[i] += 1

        # Count words and keyword hits per bin
        for word_info in seg.get("words", []):
            w_start = word_info.get("start", seg["start"])
            raw_word = word_info.get("word", "")
            w_clean = "".join(c for c in raw_word.lower() if c.isalpha())

            idx = min(int(w_start / RESOLUTION), n_bins - 1)
            word_counts[idx] += 1
            if w_clean in keywords:
                keyword_hits[idx] = min(1.0, keyword_hits[idx] + 0.5)

    # Average confidence per bin
    with np.errstate(invalid="ignore"):
        avg_conf = np.where(segment_count > 0, confidence / segment_count, 0.0)

    # Speech rate: words per second (normalise at 5 wps = max score)
    words_per_sec = word_counts / RESOLUTION
    speech_rate_n = np.clip(words_per_sec / 5.0, 0.0, 1.0)

    # Robust normalise keyword hits
    kw_max = keyword_hits.max()
    keyword_n = keyword_hits / kw_max if kw_max > 0 else keyword_hits

    # Fuse: speech rate + keyword boost + confidence
    combined = 0.45 * speech_rate_n + 0.35 * avg_conf + 0.20 * keyword_n

    times = np.arange(n_bins) * RESOLUTION
    scores = [
        {"time": float(t), "score": float(s)}
        for t, s in zip(times, combined)
        if t <= max_time
    ]

    detected = result.get("language", "unknown")
    logger.info(
        "Speech scoring done: lang=%s, %d segments, %d words, %d keyword hits",
        detected, len(segments),
        int(word_counts.sum()), int((keyword_hits > 0).sum()),
    )
    return scores
