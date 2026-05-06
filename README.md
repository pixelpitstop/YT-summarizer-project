# 🎬 YouTube Video Summarizer

## Overview
This project summarizes a single YouTube video URL into a concise, useful briefing. The pipeline is:
1. Download audio from the video.
2. Transcribe the audio locally with Whisper.
3. Summarize the transcript with a local Ollama model.
4. Store the result in SQLite for later review.

This repository is structured as a production-oriented application with package modules, configuration, persisted artifacts, and a reproducible local workflow.

## Scope
This project is production-oriented, not production-ready.

The current implementation includes package modules, local persistence, and a polished UI. A full production rollout would still require deployment infrastructure, authentication, observability integration, and operational on-call processes.

## Architecture

```mermaid
flowchart LR
    A[YouTube URL] --> B[URL Validation + Download]
    B --> C[Audio Extraction]
    C --> D[Whisper Transcription]
    D --> E[Transcript Summary Prompt]
    E --> F[Ollama Summarization]
    F --> G[Save to SQLite]
    G --> H[History + Metrics]
    F --> I[Streamlit UI Output]
    H --> I
```

## Project Structure

```text
architecture.md
technical.md
README.md
requirements.txt
main.py
modules/
    __init__.py
    youtube_handler.py
    transcription.py
    summarization.py
    database.py
    orchestrator.py
utils/
    __init__.py
    constants.py
    logger.py
data/
    summaries.db
    temp_audio/
```

## Operationalization

### Inference Cadence
- Recommended usage is single URL processing per request.
- The workflow downloads the video, transcribes it, summarizes the transcript, and stores the result.
- The app supports short, medium, and detailed summary lengths.

### Summary Strategy
- Summary length is configurable through the UI.
- Threshold-like behavior is implemented through prompt selection and summary length targets.
- History is stored locally so the same URL can be revisited later.

### Local Runtime Requirements
- `ffmpeg` must be installed and available on `PATH`.
- Ollama must be running locally.
- The `mistral` model must be pulled in Ollama.

### Public Demo Path
- The simplest free public demo path is to run the app on a machine you control and expose Streamlit through a Cloudflare Tunnel.
- This keeps Whisper, Ollama, and the SQLite database local while giving you a public URL.

## Quick Start

### 1) Install
```bash
python -m pip install -r requirements.txt
```

### 2) Prepare local services
```bash
ollama serve
ollama pull mistral
```

### 3) Run the app
```bash
streamlit run main.py
```

The app opens at `http://localhost:8501`.

### 4) Optional public demo
```bash
cloudflared tunnel --url http://localhost:8501
```

## Evaluation Detail
The app is validated through:
- URL handling and extraction logic
- Audio download fallback behavior
- Whisper transcription
- Ollama summarization
- SQLite persistence
- Streamlit UI rendering

When testing end to end, use a publicly available YouTube video and verify:
- transcript generation
- summary generation
- history save
- summary display in the UI

## Validation

Basic validation checks:
- `python -m py_compile main.py`
- Run the app and process a known-good public YouTube URL end to end.
- Confirm that the transcript, summary, and history entry all appear in the UI.

## Existing Dashboard
The Streamlit UI is the main interface:
```bash
streamlit run main.py
```

## Data
- Source: YouTube public videos
- Granularity: Single video at a time
- Target: transcript plus generated summary

## Merits
- Clear separation between UI, orchestration, download, transcription, summarization, and storage
- Config-driven runtime behavior
- Local-first privacy model
- Persistent summary history with SQLite
- Simple free public demo path through a tunnel
- Polished UI with summary-length selection and archive view

## Troubleshooting

### Ollama is not running
Start Ollama first:
```bash
ollama serve
```

### Mistral is missing
Pull the model:
```bash
ollama pull mistral
```

### FFmpeg is missing
Install it on macOS:
```bash
brew install ffmpeg
```

### The app fails on download
Try a different public YouTube URL. Some videos restrict download or extraction.

## Notes
- The repository is optimized for local execution.
- If you want a live public demo, keep the host machine running and use a tunnel.
- For a fully hosted always-on deployment, the architecture would need a cloud-compatible backend model instead of local Ollama and Whisper.
