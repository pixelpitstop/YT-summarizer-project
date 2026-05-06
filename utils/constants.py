"""Application constants and configuration."""

import os
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
TEMP_AUDIO_DIR = DATA_DIR / "temp_audio"
DB_PATH = DATA_DIR / "summaries.db"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
TEMP_AUDIO_DIR.mkdir(exist_ok=True)

# Ollama configuration
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = "mistral"
OLLAMA_TIMEOUT = 300  # seconds (Mistral can be slow on first generation)

# Whisper configuration
WHISPER_MODEL = "base"  # Options: tiny, base, small, medium, large
WHISPER_DEVICE = "cpu"  # Can change to "cuda" if GPU available

# Summary configurations
SUMMARY_LENGTHS = {
    "short": {
        "word_range": "100-150",
        "prompt_instruction": "Provide a brief summary in 100-150 words, focusing on key points only."
    },
    "medium": {
        "word_range": "200-300",
        "prompt_instruction": "Provide a balanced summary in 200-300 words covering main topics and important details."
    },
    "detailed": {
        "word_range": "400-500",
        "prompt_instruction": "Provide a comprehensive summary in 400-500 words including key points, examples, and important context."
    }
}

# YouTube settings
YOUTUBE_AUDIO_FORMAT = "best[ext=m4a]"
YOUTUBE_AUDIO_TIMEOUT = 300  # seconds

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# UI settings
APP_TITLE = "YouTube Video Summarizer"
APP_ICON = "🎬"

# Error messages
ERRORS = {
    "invalid_url": "❌ Please enter a valid YouTube URL",
    "video_unavailable": "❌ Video not found or is private",
    "ollama_offline": "❌ Ollama LLM is not running. Start it with: `ollama serve`",
    "transcription_failed": "❌ Failed to transcribe audio",
    "summarization_failed": "❌ Failed to generate summary",
    "network_error": "❌ Network connection error. Please try again.",
    "storage_error": "❌ Failed to save summary to database",
}

# Success messages
SUCCESS = {
    "download_complete": "✅ Audio downloaded successfully",
    "transcription_complete": "✅ Transcription complete",
    "summary_complete": "✅ Summary generated successfully",
    "saved_to_db": "✅ Summary saved to history",
}
