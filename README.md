# Universal Video Highlight Generator

Automatically generates short highlight reels from any long video using AI — sports, lectures, podcasts, weddings, gaming, cooking, and more.

---

## Features

- **Multi-modal analysis** — audio energy, optical flow motion detection, and facial emotion recognition combined into a single excitement score
- **Content-aware weighting** — different score weights per content type (sports, lecture, wedding, etc.)
- **AI commentary** — Ollama llama3.2 generates context-aware commentary; falls back to rule-based templates when Ollama is unavailable
- **Free text-to-speech** — Microsoft Edge TTS voices (completely free, no API key)
- **YouTube download** — paste any YouTube URL and process it directly
- **Subtitle burning** — commentary is burned as text into each clip
- **SRT export** — standard subtitle file for use in any video player
- **Zero GPU required** — runs fully on CPU

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.9+, FastAPI, uvicorn |
| Video I/O | OpenCV, FFmpeg (ffmpeg-python) |
| Audio analysis | librosa, scipy |
| Motion detection | OpenCV optical flow |
| Face/emotion | MediaPipe + DeepFace |
| Video download | yt-dlp |
| AI commentary | Ollama (llama3.2) + rule-based fallback |
| Text-to-speech | edge-tts (Microsoft Neural voices) |
| Frontend | React 18, Tailwind CSS 3, Axios |

---

## Quick Start

### 1. Install Python dependencies
```bash
pip3 install -r requirements.txt
```

### 2. Install Node dependencies
```bash
cd frontend
npm install
cd ..
```

### 3. (Optional) Install Ollama for AI commentary
```bash
# Install from https://ollama.ai then:
ollama pull llama3.2
```

### 4. Run the app
```bash
python3 start.py
```

Then open:
- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs

---

## Project Structure

```
universal-highlight-gen/
├── api/
│   ├── main.py          # FastAPI routes
│   └── pipeline.py      # Background processing orchestrator
├── ingestion/
│   └── loader.py        # File upload + YouTube download
├── detection/
│   ├── audio_scorer.py  # RMS, spectral flux, pitch variance scoring
│   ├── visual_scorer.py # Optical flow + histogram diff scoring
│   ├── face_scorer.py   # Emotion detection via DeepFace
│   └── combiner.py      # Weighted score fusion + peak detection
├── clipping/
│   └── extractor.py     # FFmpeg clip cutting
├── commentary/
│   ├── generator.py     # Ollama + rule-based commentary
│   └── tts.py           # edge-tts voice synthesis
├── output/
│   └── renderer.py      # Voiceover merge, subtitle burn, reel stitch
├── data/                # Temporary uploaded videos (auto-cleaned)
├── output_files/
│   ├── clips/           # Individual highlight clips
│   ├── audio/           # Voiceover MP3 files
│   └── reels/           # Final reel + SRT + metadata
├── frontend/            # React application
├── requirements.txt
├── start.py             # One-command launcher
└── test_pipeline.py     # Test suite
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/upload` | Upload a video file, returns `job_id` |
| POST | `/upload-url` | Download from YouTube URL, returns `job_id` |
| POST | `/process` | Start highlight generation pipeline |
| GET | `/status/{job_id}` | Poll processing progress |
| GET | `/clips/{job_id}` | Get clip metadata and preview URLs |
| GET | `/download/{job_id}/{type}` | Download `reel`, `srt`, or `metadata` |
| GET | `/clip-preview/{job_id}/{index}` | Stream individual clip video |
| GET | `/health` | Health check |

---

## Supported Content Types

| Type | Audio | Visual | Face |
|---|---|---|---|
| Sports | 40% | 40% | 20% |
| Lecture | 45% | 10% | 45% |
| Podcast | 50% | 10% | 40% |
| Wedding | 20% | 30% | 50% |
| Gaming | 30% | 50% | 20% |
| Cooking | 25% | 55% | 20% |
| Conference | 45% | 10% | 45% |
| General | 35% | 35% | 30% |

---

## Run Tests

```bash
python3 test_pipeline.py
```

---

## Notes

- DeepFace downloads face detection models on first run (~200 MB) — this is automatic
- Without Ollama, commentary uses rule-based templates with 5 variations per content type
- The app works without a GPU; processing time depends on video length and CPU speed
- Source videos are automatically deleted from `data/` after processing
