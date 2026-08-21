"""
Checkpoint management for tracking MDA automation progress.
Enables resumable runs: crash at MDA #87, resume from #88 next run.

Uses SQLite for ACID compliance and zero external dependencies.
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict, Any
from contextlib import contextmanager

from .models import MDACheckpoint, ProcessingStatus, MDARecord
from .logger import logger


class CheckpointDB:
    """
    SQLite-based checkpoint database for tracking automation progress.
    """
    
    def __init__(self, db_path: str = "./data/checkpoints.db"):
        """
        Initialize checkpoint database.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()
    
    def _init_schema(self):
        """Initialize database schema on first run."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Checkpoints table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS checkpoints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    mda_id TEXT NOT NULL,
                    mda_name TEXT NOT NULL,
                    mda_email TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    attempt_count INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    completed_at TEXT,
                    error_message TEXT,
                    error_type TEXT,
                    metadata TEXT,
                    UNIQUE(session_id, mda_id),
                    INDEX idx_session_status (session_id, status)
                )
            """)
            
            # Sessions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT UNIQUE NOT NULL,
                    excel_file TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    total_mdas INTEGER NOT NULL,
                    completed_count INTEGER DEFAULT 0,
                    failed_count INTEGER DEFAULT 0,
                    skipped_count INTEGER DEFAULT 0,
                    checkpoint_path TEXT,
                    config_path TEXT
                )
            """)
            
            logger.info("Checkpoint database schema initialized")
    
    def create_session(self, session_id: str, excel_file: str, total_mdas: int, 
                      checkpoint_path: str, config_path: Optional[str] = None) -> None:
        """Create a new automation session record."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO sessions 
                (session_id, excel_file, started_at, total_mdas, checkpoint_path, config_path)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                excel_file,
                datetime.utcnow().isoformat(),
                total_mdas,
                checkpoint_path,
                config_path
            ))
            logger.info(f"Created session: {session_id} ({total_mdas} MDAs)")
    
    def add_checkpoint(self, session_id: str, mda_record: MDARecord, 
                      status: ProcessingStatus = ProcessingStatus.PENDING) -> None:
        """Add or update MDA checkpoint."""
        mda_id = mda_record.email  # Use email as unique identifier
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            now = datetime.utcnow().isoformat()
            
            cursor.execute("""
                INSERT OR REPLACE INTO checkpoints
                (session_id, mda_id, mda_name, mda_email, status, created_at, updated_at, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                mda_id,
                mda_record.name,
                mda_record.email,
                status.value,
                now,
                now,
                json.dumps({
                    "acronym": mda_record.acronym,
                    "website_url": mda_record.website_url
                })
            ))
    
    def update_checkpoint(self, session_id: str, mda_id: str, 
                         status: ProcessingStatus, error_msg: Optional[str] = None,
                         error_type: Optional[str] = None) -> None:
        """Update MDA checkpoint with new status."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            now = datetime.utcnow().isoformat()
            
            if status == ProcessingStatus.COMPLETED:
                cursor.execute("""
                    UPDATE checkpoints
                    SET status = ?, completed_at = ?, updated_at = ?, attempt_count = attempt_count + 1
                    WHERE session_id = ? AND mda_id = ?
                """, (status.value, now, now, session_id, mda_id))
            else:
                cursor.execute("""
                    UPDATE checkpoints
                    SET status = ?, error_message = ?, error_type = ?, updated_at = ?, attempt_count = attempt_count + 1
                    WHERE session_id = ? AND mda_id = ?
                """, (status.value, error_msg, error_type, now, session_id, mda_id))
            
            logger.debug(f"Updated checkpoint: {mda_id} -> {status.value}")
    
    def get_pending_mdas(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all pending MDAs for a session (for resuming runs)."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT mda_id, mda_name, mda_email, metadata
                FROM checkpoints
                WHERE session_id = ? AND status = ?
                ORDER BY created_at ASC
            """, (session_id, ProcessingStatus.PENDING.value))
            
            results = cursor.fetchall()
            return [dict(row) for row in results]
    
    def get_failed_mdas(self, session_id: str) -> List[Dict[str, Any]]:
        """Get failed MDAs for retry."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT mda_id, mda_name, mda_email, error_message, error_type, attempt_count
                FROM checkpoints
                WHERE session_id = ? AND status = ?
                ORDER BY attempt_count DESC
            """, (session_id, ProcessingStatus.FAILED.value))
            
            results = cursor.fetchall()
            return [dict(row) for row in results]
    
    def get_session_stats(self, session_id: str) -> Dict[str, int]:
        """Get completion statistics for a session."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) as completed,
                    SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) as failed,
                    SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) as pending
                FROM checkpoints
                WHERE session_id = ?
            """, (
                ProcessingStatus.COMPLETED.value,
                ProcessingStatus.FAILED.value,
                ProcessingStatus.PENDING.value,
                session_id
            ))
            
            row = cursor.fetchone()
            return {
                "total": row[0] or 0,
                "completed": row[1] or 0,
                "failed": row[2] or 0,
                "pending": row[3] or 0,
            }
    
    def end_session(self, session_id: str) -> None:
        """Mark session as ended."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            stats = self.get_session_stats(session_id)
            
            cursor.execute("""
                UPDATE sessions
                SET ended_at = ?, completed_count = ?, failed_count = ?
                WHERE session_id = ?
            """, (
                datetime.utcnow().isoformat(),
                stats["completed"],
                stats["failed"],
                session_id
            ))
            logger.info(f"Session ended: {session_id} | Completed: {stats['completed']} | Failed: {stats['failed']}")
    
    def clear_session(self, session_id: str) -> None:
        """Clear all checkpoints for a session (for full restart)."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM checkpoints WHERE session_id = ?", (session_id,))
            cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            logger.warning(f"Cleared session: {session_id}")