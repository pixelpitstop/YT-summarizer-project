"""YouTube video handling module - Download and extract audio from YouTube URLs."""

import os
import re
from pathlib import Path
from typing import Optional

import yt_dlp

from utils.constants import YOUTUBE_AUDIO_FORMAT, YOUTUBE_AUDIO_TIMEOUT, TEMP_AUDIO_DIR
from utils.logger import get_logger

logger = get_logger("youtube_handler")


def validate_url(url: str) -> bool:
    """
    Validate if a URL is a valid YouTube link.
    
    Args:
        url: YouTube URL to validate
        
    Returns:
        bool: True if valid YouTube URL, False otherwise
    """
    # Match various YouTube URL formats
    youtube_regex = (
        r'(https?://)?(www\.)?(youtube|youtu|youtube-nocookie|videos\.)\.(com|be)/'
    )
    
    is_valid = bool(re.match(youtube_regex, url))
    
    if is_valid:
        logger.debug(f"URL validation passed: {url}")
    else:
        logger.warning(f"Invalid URL format: {url}")
    
    return is_valid


def get_video_title(url: str) -> Optional[str]:
    """
    Extract video title from YouTube URL.
    
    Args:
        url: YouTube URL
        
    Returns:
        str: Video title or None if extraction fails
    """
    try:
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            title = info.get('title', 'Unknown')
            logger.debug(f"Extracted title: {title}")
            return title
            
    except Exception as e:
        logger.error(f"Failed to extract video title: {str(e)}")
        return None


def download_audio(url: str) -> Optional[str]:
    """
    Download audio from YouTube video and save as MP3.
    
    Args:
        url: YouTube URL
        
    Returns:
        str: Path to downloaded audio file, or None if download fails
        
    Raises:
        ValueError: If URL is invalid
        Exception: For network/download errors
    """
    if not validate_url(url):
        raise ValueError("Invalid YouTube URL")
    
    try:
        logger.info(f"Starting audio download from: {url}")

        # Create a unique filename from URL or timestamp
        video_id = url.split('v=')[-1].split('&')[0] if 'v=' in url else 'unknown'
        expected_mp3 = TEMP_AUDIO_DIR / f"audio_{video_id}.mp3"

        # Prepare a list of formats to try (preferred first)
        format_attempts = [YOUTUBE_AUDIO_FORMAT, 'bestaudio', 'bestaudio/best', 'best']

        last_exception = None
        for fmt in format_attempts:
            logger.info(f"Attempting download with format: {fmt}")
            # Configure yt-dlp for this attempt
            ydl_opts = {
                'format': fmt,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                # Ensure outfile has correct extension placeholder
                'outtmpl': str(TEMP_AUDIO_DIR / f"audio_{video_id}.%(ext)s"),
                'quiet': False,
                'no_warnings': False,
                'socket_timeout': YOUTUBE_AUDIO_TIMEOUT,
            }

            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    logger.debug("Downloading video...")
                    info = ydl.extract_info(url, download=True)

                # After successful download & postprocessing, check for mp3
                if expected_mp3.exists():
                    file_size_mb = expected_mp3.stat().st_size / (1024 * 1024)
                    logger.info(f"✅ Audio downloaded successfully: {expected_mp3} ({file_size_mb:.2f} MB)")
                    return str(expected_mp3)

                # Sometimes postprocessor may produce different name; try to find matching files
                candidates = list(TEMP_AUDIO_DIR.glob(f"audio_{video_id}.*"))
                for c in candidates:
                    if c.suffix.lower() == '.mp3' and c.exists():
                        file_size_mb = c.stat().st_size / (1024 * 1024)
                        logger.info(f"✅ Audio downloaded successfully (found candidate): {c} ({file_size_mb:.2f} MB)")
                        return str(c)

                # If reached here, download finished but mp3 not found; raise to try next format
                logger.warning(f"Download finished but MP3 not found for format {fmt}. Candidates: {candidates}")

            except Exception as e:
                last_exception = e
                # If the error indicates requested format not available, try next format
                err_text = str(e)
                logger.warning(f"Download attempt with format={fmt} failed: {err_text}")
                # continue to next format
                continue

        # All format attempts failed
        if last_exception:
            logger.error(f"All download attempts failed. Last error: {str(last_exception)}")
            raise last_exception
        else:
            logger.error("All download attempts failed without exception details.")
            return None
            
    except ValueError:
        raise  # Re-raise validation errors
        
    except Exception as e:
        logger.error(f"Audio download failed: {str(e)}", exc_info=True)
        
        # Classify error type for user message
        if "Video unavailable" in str(e):
            raise Exception("Video unavailable or private")
        elif "network" in str(e).lower() or "timeout" in str(e).lower():
            raise Exception("Network error - check your internet connection")
        else:
            raise Exception(f"Download failed: {str(e)}")


def validate_audio_file(audio_path: str) -> bool:
    """
    Validate that audio file exists and is readable.
    
    Args:
        audio_path: Path to audio file
        
    Returns:
        bool: True if file is valid, False otherwise
    """
    try:
        path = Path(audio_path)
        
        if not path.exists():
            logger.error(f"Audio file not found: {audio_path}")
            return False
        
        if path.stat().st_size == 0:
            logger.error(f"Audio file is empty: {audio_path}")
            return False
        
        # Check if it's an audio file (basic check)
        if not audio_path.endswith(('.mp3', '.m4a', '.wav', '.webm')):
            logger.warning(f"Unexpected audio format: {audio_path}")
        
        logger.debug(f"Audio file validation passed: {audio_path}")
        return True
        
    except Exception as e:
        logger.error(f"Audio validation error: {str(e)}")
        return False


def cleanup_audio(audio_path: str) -> bool:
    """
    Delete temporary audio file after processing.
    
    Args:
        audio_path: Path to audio file to delete
        
    Returns:
        bool: True if deleted successfully, False otherwise
    """
    try:
        path = Path(audio_path)
        
        if path.exists():
            path.unlink()
            logger.info(f"Cleaned up audio file: {audio_path}")
            return True
        else:
            logger.warning(f"Audio file not found for cleanup: {audio_path}")
            return False
            
    except Exception as e:
        logger.error(f"Failed to cleanup audio file: {str(e)}")
        return False
