"""Orchestrator module - Coordinates the entire summarization workflow."""

from typing import Dict, Optional, Tuple

from modules import youtube_handler, transcription, summarization, database
from utils.constants import ERRORS, SUCCESS
from utils.logger import get_logger

logger = get_logger("orchestrator")


class YouTubeSummarizerWorkflow:
    """Main workflow orchestrator for YouTube video summarization."""
    
    def __init__(self):
        """Initialize the workflow and database."""
        self.initialize()
    
    def initialize(self) -> bool:
        """
        Initialize the application (database, model checks).
        
        Returns:
            bool: True if initialization successful, False otherwise
        """
        try:
            logger.info("Initializing YouTube Summarizer...")
            
            # Initialize database
            database.init_db()
            
            # Check Ollama connection
            if not summarization.check_ollama_connection():
                logger.error("⚠️ Ollama is not running")
                return False
            
            # Check if Mistral model is available
            if not summarization.check_model_available():
                logger.error(f"⚠️ Mistral model not found")
                logger.info("Install with: ollama pull mistral")
                return False
            
            logger.info("✅ Initialization complete")
            return True
            
        except Exception as e:
            logger.error(f"Initialization failed: {str(e)}", exc_info=True)
            return False
    
    def process_youtube_video(
        self,
        url: str,
        summary_length: str = "medium"
    ) -> Dict:
        """
        Complete workflow: Download → Transcribe → Summarize → Store.
        
        Args:
            url: YouTube URL
            summary_length: Summary length preference (short/medium/detailed)
            
        Returns:
            dict: Result containing status, summary, and metadata
        """
        result = {
            "success": False,
            "url": url,
            "title": None,
            "transcript": None,
            "summary": None,
            "length_type": summary_length,
            "message": "",
            "error": None,
            "summary_id": None,
        }
        
        audio_path = None
        
        try:
            logger.info("=" * 60)
            logger.info(f"Starting workflow for URL: {url}")
            logger.info("=" * 60)
            
            # Step 1: Validate URL
            logger.info("Step 1: Validating YouTube URL...")
            if not youtube_handler.validate_url(url):
                result["error"] = ERRORS["invalid_url"]
                result["message"] = "Invalid YouTube URL format"
                logger.error(result["error"])
                return result
            
            # Step 2: Download audio
            logger.info("Step 2: Downloading audio from YouTube...")
            try:
                audio_path = youtube_handler.download_audio(url)
                if not audio_path:
                    result["error"] = ERRORS["video_unavailable"]
                    result["message"] = "Failed to download video"
                    logger.error(result["error"])
                    return result
                
                result["message"] = SUCCESS["download_complete"]
                logger.info(result["message"])
                
            except ValueError as e:
                result["error"] = ERRORS["invalid_url"]
                result["message"] = str(e)
                logger.error(result["error"])
                return result
            except Exception as e:
                result["error"] = ERRORS["video_unavailable"]
                result["message"] = str(e)
                logger.error(result["error"])
                return result
            
            # Step 3: Get video title
            logger.info("Step 3: Extracting video metadata...")
            result["title"] = youtube_handler.get_video_title(url)
            logger.info(f"Video title: {result['title']}")
            
            # Step 4: Validate audio
            logger.info("Step 4: Validating audio file...")
            if not transcription.validate_audio(audio_path):
                result["error"] = ERRORS["transcription_failed"]
                result["message"] = "Audio validation failed"
                logger.error(result["error"])
                return result
            
            # Step 5: Transcribe audio
            logger.info("Step 5: Transcribing audio (this may take a few minutes)...")
            try:
                result["transcript"] = transcription.transcribe_audio(audio_path)
                result["message"] = SUCCESS["transcription_complete"]
                logger.info(result["message"])
                
            except Exception as e:
                result["error"] = ERRORS["transcription_failed"]
                result["message"] = str(e)
                logger.error(result["error"])
                return result
            
            # Step 6: Generate summary
            logger.info(f"Step 6: Generating {summary_length} summary using Mistral...")
            try:
                result["summary"] = summarization.generate_summary(
                    result["transcript"],
                    summary_length
                )
                result["message"] = SUCCESS["summary_complete"]
                logger.info(result["message"])
                
            except Exception as e:
                result["error"] = ERRORS["summarization_failed"]
                result["message"] = str(e)
                logger.error(result["error"])
                return result
            
            # Step 7: Save to database
            logger.info("Step 7: Saving summary to database...")
            try:
                summary_id = database.save_summary(
                    url=url,
                    title=result["title"],
                    transcript=result["transcript"],
                    summary=result["summary"],
                    length_type=summary_length
                )
                
                if summary_id:
                    result["summary_id"] = summary_id
                    result["message"] = SUCCESS["saved_to_db"]
                    logger.info(f"{result['message']} (ID: {summary_id})")
                else:
                    result["error"] = ERRORS["storage_error"]
                    logger.error(result["error"])
                    return result
                    
            except Exception as e:
                result["error"] = ERRORS["storage_error"]
                result["message"] = str(e)
                logger.error(result["error"])
                return result
            
            # Success!
            result["success"] = True
            logger.info("=" * 60)
            logger.info("✅ Workflow completed successfully!")
            logger.info("=" * 60)
            return result
            
        except Exception as e:
            logger.error(f"Unexpected workflow error: {str(e)}", exc_info=True)
            result["error"] = "Unexpected error occurred"
            result["message"] = str(e)
            return result
            
        finally:
            # Cleanup temporary audio file
            if audio_path:
                logger.info("Step 8: Cleaning up temporary files...")
                youtube_handler.cleanup_audio(audio_path)
                logger.info("✅ Cleanup complete")
    
    def get_summary_history(self, limit: int = 50) -> list:
        """
        Get user's summary history.
        
        Args:
            limit: Maximum number of summaries to retrieve
            
        Returns:
            list: List of stored summaries
        """
        try:
            summaries = database.get_all_summaries(limit)
            logger.info(f"Retrieved {len(summaries)} summaries from history")
            return summaries
        except Exception as e:
            logger.error(f"Failed to get history: {str(e)}")
            return []
    
    def get_summary_by_id(self, summary_id: int) -> Optional[Dict]:
        """
        Retrieve a specific summary by ID.
        
        Args:
            summary_id: ID of the summary
            
        Returns:
            dict: Summary data or None
        """
        try:
            return database.get_summary(summary_id)
        except Exception as e:
            logger.error(f"Failed to retrieve summary: {str(e)}")
            return None
    
    def regenerate_summary(self, summary_id: int, new_length: str) -> Optional[str]:
        """
        Regenerate a summary with a different length using the stored transcript.
        
        Args:
            summary_id: ID of the stored summary
            new_length: New summary length (short/medium/detailed)
            
        Returns:
            str: New summary or None if failed
        """
        try:
            # Get the stored summary
            stored = database.get_summary(summary_id)
            if not stored:
                logger.error(f"Summary not found: {summary_id}")
                return None
            
            # Regenerate with different length
            transcript = stored["transcript"]
            new_summary = summarization.generate_summary(transcript, new_length)
            
            # Update in database
            database.save_summary(
                url=stored["url"],
                title=stored["title"],
                transcript=transcript,
                summary=new_summary,
                length_type=new_length
            )
            
            logger.info(f"Summary regenerated with length: {new_length}")
            return new_summary
            
        except Exception as e:
            logger.error(f"Failed to regenerate summary: {str(e)}")
            return None
    
    def get_stats(self) -> Dict:
        """Get application statistics."""
        try:
            return database.get_stats()
        except Exception as e:
            logger.error(f"Failed to get stats: {str(e)}")
            return {}


# Global instance
_workflow = None


def get_workflow() -> YouTubeSummarizerWorkflow:
    """Get or create the global workflow instance."""
    global _workflow
    if _workflow is None:
        _workflow = YouTubeSummarizerWorkflow()
    return _workflow
