"""Transcription module - Convert audio to text using Whisper."""

from pathlib import Path
from typing import Optional

import whisper

from utils.constants import WHISPER_MODEL, WHISPER_DEVICE
from utils.logger import get_logger

logger = get_logger("transcription")


def load_model():
    """
    Load Whisper model.
    
    Returns:
        whisper.Whisper: Loaded Whisper model
    """
    try:
        logger.info(f"Loading Whisper model: {WHISPER_MODEL}")
        model = whisper.load_model(WHISPER_MODEL, device=WHISPER_DEVICE)
        logger.info("✅ Whisper model loaded successfully")
        return model
    except Exception as e:
        logger.error(f"Failed to load Whisper model: {str(e)}", exc_info=True)
        raise


def transcribe_audio(audio_path: str) -> Optional[str]:
    """
    Transcribe audio file to text using Whisper.
    
    Args:
        audio_path: Path to audio file
        
    Returns:
        str: Transcribed text, or None if transcription fails
        
    Raises:
        ValueError: If audio file doesn't exist or is invalid
        Exception: For transcription errors
    """
    # Validate file exists
    path = Path(audio_path)
    if not path.exists():
        raise ValueError(f"Audio file not found: {audio_path}")
    
    try:
        logger.info(f"Starting transcription: {audio_path}")
        
        # Load model
        model = load_model()
        
        # Transcribe
        logger.debug("Transcribing audio...")
        result = model.transcribe(audio_path, language="en")
        
        transcript = result.get("text", "").strip()
        
        if not transcript:
            logger.warning("Transcription resulted in empty text")
            raise Exception("Transcription produced no text")
        
        # Log statistics
        word_count = len(transcript.split())
        logger.info(f"✅ Transcription complete - {word_count} words")
        logger.debug(f"Transcript preview: {transcript[:200]}...")
        
        return transcript
        
    except ValueError:
        raise  # Re-raise validation errors
        
    except Exception as e:
        logger.error(f"Transcription failed: {str(e)}", exc_info=True)
        raise Exception(f"Transcription error: {str(e)}")


def validate_audio(audio_path: str) -> bool:
    """
    Validate audio file for transcription.
    
    Args:
        audio_path: Path to audio file
        
    Returns:
        bool: True if audio file is valid for transcription
    """
    try:
        path = Path(audio_path)
        
        # Check file exists
        if not path.exists():
            logger.error(f"Audio file not found: {audio_path}")
            return False
        
        # Check file size (should be at least 100KB)
        file_size_kb = path.stat().st_size / 1024
        if file_size_kb < 100:
            logger.error(f"Audio file too small ({file_size_kb:.2f}KB): {audio_path}")
            return False
        
        # Check file extension
        valid_extensions = {'.mp3', '.m4a', '.wav', '.webm', '.ogg', '.flac'}
        if path.suffix.lower() not in valid_extensions:
            logger.warning(f"Unexpected audio format: {path.suffix}")
        
        logger.debug(f"Audio validation passed: {audio_path}")
        return True
        
    except Exception as e:
        logger.error(f"Audio validation error: {str(e)}")
        return False
