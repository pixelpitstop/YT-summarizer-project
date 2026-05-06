"""Summarization module - Generate summaries using Ollama LLM."""

from typing import Optional

import requests

from utils.constants import OLLAMA_HOST, OLLAMA_MODEL, OLLAMA_TIMEOUT, SUMMARY_LENGTHS
from utils.logger import get_logger

logger = get_logger("summarization")


def check_ollama_connection() -> bool:
    """
    Check if Ollama service is running and accessible.
    
    Returns:
        bool: True if Ollama is reachable, False otherwise
    """
    try:
        health_url = f"{OLLAMA_HOST}/api/tags"
        response = requests.get(health_url, timeout=5)
        is_healthy = response.status_code == 200
        
        if is_healthy:
            logger.info(f"✅ Ollama connection verified at {OLLAMA_HOST}")
        else:
            logger.warning(f"Ollama health check failed with status {response.status_code}")
        
        return is_healthy
        
    except requests.exceptions.ConnectionError:
        logger.error(f"Cannot connect to Ollama at {OLLAMA_HOST}")
        return False
    except Exception as e:
        logger.error(f"Ollama connection check failed: {str(e)}")
        return False


def check_model_available(model_name: str = OLLAMA_MODEL) -> bool:
    """
    Check if a specific model is available in Ollama.
    
    Args:
        model_name: Name of the model to check
        
    Returns:
        bool: True if model is available, False otherwise
    """
    try:
        url = f"{OLLAMA_HOST}/api/tags"
        response = requests.get(url, timeout=5)
        
        if response.status_code != 200:
            logger.error(f"Failed to fetch model list: {response.status_code}")
            return False
        
        data = response.json()
        models = [model.get('name', '').split(':')[0] for model in data.get('models', [])]
        
        is_available = model_name in models
        
        if is_available:
            logger.info(f"✅ Model '{model_name}' is available")
        else:
            logger.warning(f"Model '{model_name}' not found. Available: {models}")
        
        return is_available
        
    except Exception as e:
        logger.error(f"Failed to check model availability: {str(e)}")
        return False


def generate_summary(transcript: str, length: str = "medium") -> Optional[str]:
    """
    Generate a summary of the transcript using Ollama.
    
    Args:
        transcript: Full transcript text to summarize
        length: Summary length type - "short", "medium", or "detailed"
        
    Returns:
        str: Generated summary, or None if generation fails
        
    Raises:
        ValueError: If length is invalid or transcript is empty
        Exception: For API/connection errors
    """
    # Validate inputs
    if not transcript or not transcript.strip():
        raise ValueError("Transcript cannot be empty")
    
    if length not in SUMMARY_LENGTHS:
        raise ValueError(f"Invalid length: {length}. Choose from: {list(SUMMARY_LENGTHS.keys())}")
    
    try:
        # Check connection
        if not check_ollama_connection():
            raise Exception("Ollama service is not running. Start it with: ollama serve")
        
        # Check model availability
        if not check_model_available():
            raise Exception(f"Model '{OLLAMA_MODEL}' not found. Install with: ollama pull {OLLAMA_MODEL}")
        
        logger.info(f"Generating {length} summary using {OLLAMA_MODEL}...")
        
        # Get prompt instruction
        instruction = SUMMARY_LENGTHS[length]["prompt_instruction"]
        
        # Construct prompt
        prompt = f"""You are an expert at summarizing video content. Here is a YouTube video transcript that you need to summarize.

INSTRUCTION: {instruction}

TRANSCRIPT:
{transcript}

SUMMARY:"""
        
        # Call Ollama API
        url = f"{OLLAMA_HOST}/api/generate"
        payload = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,  # Balanced between creativity and consistency
                "top_p": 0.9,        # Nucleus sampling
                "top_k": 40,         # Top-k sampling
            }
        }
        
        logger.debug(f"Sending request to Ollama: {OLLAMA_MODEL}")
        
        response = requests.post(
            url,
            json=payload,
            timeout=OLLAMA_TIMEOUT
        )
        
        if response.status_code != 200:
            logger.error(f"Ollama API error: {response.status_code}")
            logger.error(f"Response: {response.text}")
            raise Exception(f"Ollama returned status {response.status_code}")
        
        data = response.json()
        summary = data.get("response", "").strip()
        
        if not summary:
            logger.error("Ollama returned empty summary")
            raise Exception("Empty response from LLM")
        
        # Log statistics
        word_count = len(summary.split())
        logger.info(f"✅ {length.capitalize()} summary generated - {word_count} words")
        logger.debug(f"Summary preview: {summary[:200]}...")
        
        return summary
        
    except ValueError:
        raise  # Re-raise validation errors
    except Exception as e:
        logger.error(f"Summary generation failed: {str(e)}", exc_info=True)
        raise


def batch_generate_summaries(transcript: str) -> dict:
    """
    Generate all three summary lengths for the same transcript.
    
    Args:
        transcript: Full transcript text
        
    Returns:
        dict: Dictionary with keys 'short', 'medium', 'detailed' containing summaries
    """
    results = {}
    
    for length in SUMMARY_LENGTHS.keys():
        try:
            logger.info(f"Generating {length} summary...")
            results[length] = generate_summary(transcript, length)
        except Exception as e:
            logger.error(f"Failed to generate {length} summary: {str(e)}")
            results[length] = None
    
    return results
