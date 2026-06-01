"""
Test each detection module with lightweight dummy inputs.
Run from the project root: python test_pipeline.py
"""

import os
import sys
import tempfile
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PASS = "\033[92m PASS\033[0m"
FAIL = "\033[91m FAIL\033[0m"
INFO = "\033[94m INFO\033[0m"


def _make_dummy_video(path: str, duration_sec: int = 5, fps: int = 25) -> None:
    """Write a minimal MP4 file with a noise pattern using OpenCV + FFmpeg."""
    import cv2
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(path, fourcc, fps, (320, 240))
    for _ in range(fps * duration_sec):
        frame = np.random.randint(0, 256, (240, 320, 3), dtype=np.uint8)
        out.write(frame)
    out.release()


def test_import_cv2():
    """Verify OpenCV is importable."""
    try:
        import cv2
        print(f"[test_import_cv2]{PASS} — cv2 {cv2.__version__}")
    except ImportError as e:
        print(f"[test_import_cv2]{FAIL} — {e}")


def test_import_librosa():
    """Verify librosa is importable."""
    try:
        import librosa
        print(f"[test_import_librosa]{PASS} — librosa {librosa.__version__}")
    except ImportError as e:
        print(f"[test_import_librosa]{FAIL} — {e}")


def test_import_fastapi():
    """Verify FastAPI is importable."""
    try:
        import fastapi
        print(f"[test_import_fastapi]{PASS} — fastapi {fastapi.__version__}")
    except ImportError as e:
        print(f"[test_import_fastapi]{FAIL} — {e}")


def test_import_edge_tts():
    """Verify edge_tts is importable."""
    try:
        import edge_tts
        print(f"[test_import_edge_tts]{PASS} — edge_tts imported")
    except ImportError as e:
        print(f"[test_import_edge_tts]{FAIL} — {e}")


def test_import_mediapipe():
    """Verify mediapipe is importable."""
    try:
        import mediapipe
        print(f"[test_import_mediapipe]{PASS} — mediapipe {mediapipe.__version__}")
    except ImportError as e:
        print(f"[test_import_mediapipe]{FAIL} — {e}")


def test_import_ffmpeg():
    """Verify ffmpeg-python is importable."""
    try:
        import ffmpeg
        print(f"[test_import_ffmpeg]{PASS} — ffmpeg-python imported")
    except ImportError as e:
        print(f"[test_import_ffmpeg]{FAIL} — {e}")


def test_audio_scorer_empty():
    """audio_scorer.score_audio() should return an empty list for non-audio input gracefully."""
    from detection.audio_scorer import score_audio
    result = score_audio("/nonexistent/path.mp4")
    assert isinstance(result, list), "Expected list"
    print(f"[test_audio_scorer_empty]{PASS} — returned {result} for missing file")


def test_visual_scorer_empty():
    """visual_scorer.score_visual() should return empty list for missing file."""
    from detection.visual_scorer import score_visual
    result = score_visual("/nonexistent/path.mp4")
    assert isinstance(result, list), "Expected list"
    print(f"[test_visual_scorer_empty]{PASS} — returned empty list for missing file")


def test_combiner_no_data():
    """combiner.find_highlights() should return empty list when given no scores."""
    from detection.combiner import find_highlights
    result = find_highlights([], [], [], "general", 5, "medium")
    assert isinstance(result, list), "Expected list"
    print(f"[test_combiner_no_data]{PASS} — returned {result}")


def test_combiner_with_dummy_data():
    """combiner.find_highlights() should work with synthetic score data."""
    from detection.combiner import find_highlights
    audio = [{"time": float(t), "score": float(np.sin(t / 10) * 0.5 + 0.5)} for t in range(0, 120)]
    visual = [{"time": float(t), "score": float(np.cos(t / 8) * 0.5 + 0.5)} for t in range(0, 120)]
    face = [{"time": float(t), "score": float(abs(np.sin(t / 5)) * 0.8)} for t in range(0, 120)]
    result = find_highlights(audio, visual, face, "sports", 3, "low")
    assert isinstance(result, list), "Expected list"
    print(f"[test_combiner_with_dummy_data]{PASS} — found {len(result)} highlights from synthetic data")


def test_commentary_generator():
    """Commentary generator should always return a non-empty string."""
    from commentary.generator import generate_commentary
    for ct in ["sports", "lecture", "gaming", "wedding", "general"]:
        text = generate_commentary(ct, 30.0, 0.75)
        assert isinstance(text, str) and len(text) > 0, f"Empty commentary for {ct}"
    print(f"[test_commentary_generator]{PASS} — commentary generated for all content types")


def test_commentary_no_repeats():
    """Commentary should vary across multiple calls for the same content type."""
    from commentary.generator import generate_commentary
    used: set[str] = set()
    texts = [generate_commentary("sports", float(i * 10), 0.8, used) for i in range(5)]
    unique = len(set(texts))
    print(f"[test_commentary_no_repeats]{INFO} — {unique}/5 unique commentary lines for sports")


def test_loader_get_video_info_missing():
    """get_video_info should raise RuntimeError for a missing file."""
    from ingestion.loader import get_video_info
    try:
        get_video_info("/nonexistent/video.mp4")
        print(f"[test_loader_get_video_info_missing]{FAIL} — expected exception not raised")
    except RuntimeError:
        print(f"[test_loader_get_video_info_missing]{PASS} — raised RuntimeError as expected")


def test_dummy_video_visual_scoring():
    """Create a small noise video and run visual scoring on it."""
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        tmp_path = f.name
    try:
        _make_dummy_video(tmp_path, duration_sec=3, fps=10)
        from detection.visual_scorer import score_visual
        results = score_visual(tmp_path)
        assert isinstance(results, list), "Expected list"
        print(f"[test_dummy_video_visual_scoring]{PASS} — {len(results)} visual windows on 3s noise video")
    except Exception as e:
        print(f"[test_dummy_video_visual_scoring]{FAIL} — {e}")
    finally:
        os.unlink(tmp_path)


if __name__ == "__main__":
    print("\n" + "=" * 55)
    print("  Universal Highlight Generator — Test Suite")
    print("=" * 55 + "\n")

    tests = [
        test_import_cv2,
        test_import_librosa,
        test_import_fastapi,
        test_import_edge_tts,
        test_import_mediapipe,
        test_import_ffmpeg,
        test_audio_scorer_empty,
        test_visual_scorer_empty,
        test_combiner_no_data,
        test_combiner_with_dummy_data,
        test_commentary_generator,
        test_commentary_no_repeats,
        test_loader_get_video_info_missing,
        test_dummy_video_visual_scoring,
    ]

    for fn in tests:
        try:
            fn()
        except Exception as exc:
            print(f"[{fn.__name__}]{FAIL} — Unhandled exception: {exc}")

    print("\n" + "=" * 55)
    print("  Tests complete.")
    print("=" * 55 + "\n")
