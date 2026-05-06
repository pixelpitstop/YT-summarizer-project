# YT Summarizer - Architecture Document

## Project Overview
A YouTube video summarizer that extracts audio, transcribes it, and generates summaries using a local LLM (Ollama).

## Architecture Principles
1. **Modularity**: Each component has a single responsibility
2. **Separation of Concerns**: UI, business logic, and external integrations are decoupled
3. **Clean Data Flow**: Clear input → process → output paths
4. **Reusability**: Components can be tested and used independently

---

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    Streamlit UI Layer                       │
│  - URL Input                                                │
│  - Summary Length Selection                                 │
│  - Results Display & History                                │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│              Application Logic Layer                        │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Orchestrator (main.py)                               │   │
│  │ - Coordinates workflow                              │   │
│  │ - Error handling                                    │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────────────────┬────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
┌───────▼────────┐ ┌─────▼──────┐ ┌──────▼────────┐
│  YouTube Module│ │Transcription│ │ Summarization │
│  (youtube.py)  │ │  (whisper)  │ │   (ollama)    │
│ - Download     │ │ - Extract   │ │ - Generate    │
│ - Extract Audio│ │   audio     │ │   summaries   │
└────────────────┘ └─────────────┘ └───────────────┘
        │                │                │
        └────────────────┼────────────────┘
                         │
        ┌────────────────▼────────────────┐
        │   Data Persistence Layer        │
        │  (database.py)                  │
        │ - SQLite for storing summaries  │
        │ - CRUD operations               │
        └─────────────────────────────────┘
```

---

## Module Breakdown

### 1. **UI Layer** (`ui.py`)
**Responsibility**: Present user interface and handle user interactions

**Components**:
- YouTube URL input field
- Summary length selector (short/medium/detailed)
- Process button
- Display area for results
- Summary history sidebar

**Data Flow**:
- Input: URL + length preference
- Output: Display summary or error message

---

### 2. **YouTube Module** (`modules/youtube_handler.py`)
**Responsibility**: Handle YouTube URL validation and audio extraction

**Key Functions**:
- `validate_url(url)` → bool: Validate if URL is a valid YouTube link
- `download_audio(url)` → str: Download and return path to audio file
- `cleanup_audio(filepath)` → None: Remove downloaded audio after processing

**Dependencies**: `yt-dlp`

**Error Handling**:
- Invalid URL format
- Video unavailable
- Network issues
- Insufficient disk space

---

### 3. **Transcription Module** (`modules/transcription.py`)
**Responsibility**: Convert audio to text

**Key Functions**:
- `transcribe_audio(audio_path)` → str: Use Whisper to transcribe
- `validate_audio(audio_path)` → bool: Check if audio file is valid

**Dependencies**: `openai-whisper` (local, lightweight)

**Error Handling**:
- Corrupted audio file
- Unsupported audio format
- Transcription timeout

---

### 4. **Summarization Module** (`modules/summarization.py`)
**Responsibility**: Generate summaries using local Ollama LLM

**Key Functions**:
- `generate_summary(transcript, length)` → str: Generate summary
- `validate_ollama_connection()` → bool: Check if Ollama is running

**Parameters**:
- `length`: "short" (100-150 words) | "medium" (200-300 words) | "detailed" (400-500 words)

**Dependencies**: `requests` (to call Ollama API)

**Error Handling**:
- Ollama not running
- API timeout
- Empty transcript

---

### 5. **Database Module** (`modules/database.py`)
**Responsibility**: Persistent storage of summaries

**Key Functions**:
- `init_db()` → None: Create database schema
- `save_summary(url, transcript, summary, length)` → int: Save and return ID
- `get_summary(id)` → dict: Retrieve summary by ID
- `get_all_summaries()` → list: Get all stored summaries
- `delete_summary(id)` → bool: Remove a summary

**Schema**:
```
summaries (
  id: INTEGER PRIMARY KEY,
  url: TEXT UNIQUE,
  title: TEXT,
  transcript: TEXT,
  summary: TEXT,
  length_type: TEXT (short/medium/detailed),
  created_at: TIMESTAMP
)
```

---

### 6. **Main Orchestrator** (`main.py`)
**Responsibility**: Coordinate entire workflow

**Workflow**:
1. Validate input (URL, Ollama connection)
2. Download audio
3. Transcribe
4. Summarize
5. Store in database
6. Return to UI
7. Cleanup (delete audio file)

**Error Handling**: Comprehensive try-catch with user-friendly messages

---

## Data Flow Diagram

```
User Input (URL + Length)
        ↓
Validate Input
        ↓
Download Audio (YouTube)
        ↓
Transcribe (Whisper)
        ↓
Generate Summary (Ollama)
        ↓
Store in DB
        ↓
Display to User & History
        ↓
Cleanup Temp Files
```

---

## Error Handling Strategy

| Error Type | Module | User Message | Retry? |
|-----------|--------|--------------|--------|
| Invalid URL | youtube_handler | "Please enter a valid YouTube URL" | No |
| Video unavailable | youtube_handler | "Video not found or private" | No |
| Ollama not running | summarization | "Local LLM not running. Start Ollama." | Yes |
| Network timeout | youtube/summarization | "Connection timeout. Try again." | Yes |
| Corrupted audio | transcription | "Audio extraction failed" | No |

---

## Project Structure

```
YT-summarizer-project/
├── architecture.md          (This file)
├── technical.md             (Technical decisions)
├── requirements.txt         (Dependencies)
├── main.py                  (Orchestrator & UI)
├── modules/
│   ├── __init__.py
│   ├── youtube_handler.py   (YouTube operations)
│   ├── transcription.py     (Whisper transcription)
│   ├── summarization.py     (Ollama integration)
│   └── database.py          (SQLite storage)
├── utils/
│   ├── __init__.py
│   ├── logger.py            (Logging utilities)
│   └── constants.py         (App constants)
├── data/
│   ├── summaries.db         (SQLite database - auto-created)
│   └── temp_audio/          (Temporary files - auto-cleaned)
└── .gitignore               (Exclude DB, temp files)
```

---

## Technology Choices

| Component | Technology | Reason |
|-----------|-----------|--------|
| UI | Streamlit | Easy, fast, built-in caching |
| Audio Download | yt-dlp | Reliable, maintained, lightweight |
| Transcription | Whisper (Local) | Accurate, runs offline, free |
| LLM | Ollama (Local) | Runs locally, privacy-preserving |
| Database | SQLite | Lightweight, no setup, perfect for local app |
| HTTP Requests | requests | Simple, standard |

---

## Performance Considerations

1. **Caching**: Cache Ollama responses for same transcript (future optimization)
2. **Async Processing**: Keep UI responsive during long operations
3. **Temp File Cleanup**: Delete audio after transcription (saves disk space)
4. **Database Indexing**: Index by URL for faster lookups

---

## Future Enhancements

1. Multi-URL batch processing
2. Different LLM models selection
3. Custom summarization prompts
4. Export summaries (PDF, TXT)
5. YouTube playlist support
6. API endpoint (FastAPI)

---

## Testing Strategy

1. **Unit Tests**: Test each module independently
2. **Integration Tests**: Test workflow end-to-end
3. **Error Cases**: Invalid URLs, network issues, offline Ollama
4. **Performance**: Monitor transcription and summarization time

---

## Deployment Notes

- **Local Development**: Works as-is with local Ollama instance
- **Dependencies**: Python 3.9+, Ollama running on localhost:11434
- **Disk Space**: Ensure 2-3GB free for audio downloads and models
