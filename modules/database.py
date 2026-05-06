"""Database module - SQLite storage for summaries."""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict

from utils.constants import DB_PATH
from utils.logger import get_logger

logger = get_logger("database")


def init_db() -> None:
    """Initialize SQLite database with schema."""
    try:
        connection = sqlite3.connect(str(DB_PATH))
        cursor = connection.cursor()
        
        # Create summaries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                title TEXT,
                transcript TEXT NOT NULL,
                summary TEXT NOT NULL,
                length_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create index on URL for faster lookups
        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_url ON summaries(url)
        """)
        
        # Create index on created_at for sorting
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_created_at ON summaries(created_at)
        """)
        
        connection.commit()
        connection.close()
        
        logger.info(f"✅ Database initialized at {DB_PATH}")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {str(e)}", exc_info=True)
        raise


def save_summary(
    url: str,
    title: Optional[str],
    transcript: str,
    summary: str,
    length_type: str
) -> Optional[int]:
    """
    Save a summary to the database.
    
    Args:
        url: YouTube URL
        title: Video title (optional)
        transcript: Full transcript text
        summary: Generated summary
        length_type: Summary length type (short/medium/detailed)
        
    Returns:
        int: ID of the saved summary, or None if save fails
    """
    try:
        connection = sqlite3.connect(str(DB_PATH))
        cursor = connection.cursor()
        
        # Check if URL already exists
        cursor.execute("SELECT id FROM summaries WHERE url = ?", (url,))
        existing = cursor.fetchone()
        
        if existing:
            # Update existing record
            summary_id = existing[0]
            cursor.execute("""
                UPDATE summaries
                SET title = ?, transcript = ?, summary = ?, length_type = ?
                WHERE id = ?
            """, (title, transcript, summary, length_type, summary_id))
            logger.info(f"Updated existing summary record (ID: {summary_id})")
        else:
            # Insert new record
            cursor.execute("""
                INSERT INTO summaries (url, title, transcript, summary, length_type)
                VALUES (?, ?, ?, ?, ?)
            """, (url, title, transcript, summary, length_type))
            summary_id = cursor.lastrowid
            logger.info(f"Saved new summary (ID: {summary_id})")
        
        connection.commit()
        connection.close()
        
        logger.debug(f"Summary stored with ID: {summary_id}")
        return summary_id
        
    except sqlite3.IntegrityError as e:
        logger.error(f"Database integrity error (duplicate URL?): {str(e)}")
        return None
    except Exception as e:
        logger.error(f"Failed to save summary: {str(e)}", exc_info=True)
        return None


def get_summary(summary_id: int) -> Optional[Dict]:
    """
    Retrieve a summary by ID.
    
    Args:
        summary_id: ID of the summary
        
    Returns:
        dict: Summary data or None if not found
    """
    try:
        connection = sqlite3.connect(str(DB_PATH))
        connection.row_factory = sqlite3.Row  # Return as dict-like objects
        cursor = connection.cursor()
        
        cursor.execute("""
            SELECT id, url, title, transcript, summary, length_type, created_at
            FROM summaries
            WHERE id = ?
        """, (summary_id,))
        
        row = cursor.fetchone()
        connection.close()
        
        if row:
            logger.debug(f"Retrieved summary ID: {summary_id}")
            return dict(row)
        else:
            logger.warning(f"Summary not found: ID {summary_id}")
            return None
            
    except Exception as e:
        logger.error(f"Failed to retrieve summary: {str(e)}", exc_info=True)
        return None


def get_summary_by_url(url: str) -> Optional[Dict]:
    """
    Retrieve a summary by URL.
    
    Args:
        url: YouTube URL
        
    Returns:
        dict: Summary data or None if not found
    """
    try:
        connection = sqlite3.connect(str(DB_PATH))
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()
        
        cursor.execute("""
            SELECT id, url, title, transcript, summary, length_type, created_at
            FROM summaries
            WHERE url = ?
        """, (url,))
        
        row = cursor.fetchone()
        connection.close()
        
        if row:
            logger.debug(f"Retrieved summary by URL")
            return dict(row)
        else:
            logger.debug(f"No summary found for URL")
            return None
            
    except Exception as e:
        logger.error(f"Failed to retrieve summary by URL: {str(e)}", exc_info=True)
        return None


def get_all_summaries(limit: int = 50) -> List[Dict]:
    """
    Retrieve all stored summaries, ordered by most recent first.
    
    Args:
        limit: Maximum number of summaries to return
        
    Returns:
        list: List of summary dictionaries
    """
    try:
        connection = sqlite3.connect(str(DB_PATH))
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()
        
        cursor.execute("""
            SELECT id, url, title, transcript, summary, length_type, created_at
            FROM summaries
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,))
        
        rows = cursor.fetchall()
        connection.close()
        
        summaries = [dict(row) for row in rows]
        logger.debug(f"Retrieved {len(summaries)} summaries")
        return summaries
        
    except Exception as e:
        logger.error(f"Failed to retrieve all summaries: {str(e)}", exc_info=True)
        return []


def delete_summary(summary_id: int) -> bool:
    """
    Delete a summary by ID.
    
    Args:
        summary_id: ID of the summary to delete
        
    Returns:
        bool: True if deleted successfully, False otherwise
    """
    try:
        connection = sqlite3.connect(str(DB_PATH))
        cursor = connection.cursor()
        
        cursor.execute("DELETE FROM summaries WHERE id = ?", (summary_id,))
        
        deleted_rows = cursor.rowcount
        connection.commit()
        connection.close()
        
        if deleted_rows > 0:
            logger.info(f"Deleted summary ID: {summary_id}")
            return True
        else:
            logger.warning(f"Summary not found for deletion: ID {summary_id}")
            return False
            
    except Exception as e:
        logger.error(f"Failed to delete summary: {str(e)}", exc_info=True)
        return False


def get_stats() -> Dict:
    """
    Get database statistics.
    
    Returns:
        dict: Statistics including total summaries, oldest, newest
    """
    try:
        connection = sqlite3.connect(str(DB_PATH))
        cursor = connection.cursor()
        
        # Total count
        cursor.execute("SELECT COUNT(*) FROM summaries")
        total_count = cursor.fetchone()[0]
        
        # Oldest and newest
        cursor.execute("""
            SELECT MIN(created_at), MAX(created_at)
            FROM summaries
        """)
        oldest, newest = cursor.fetchone()
        
        connection.close()
        
        stats = {
            "total_summaries": total_count,
            "oldest_created": oldest,
            "newest_created": newest,
            "database_path": str(DB_PATH)
        }
        
        logger.debug(f"Database stats: {stats}")
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get stats: {str(e)}", exc_info=True)
        return {}
