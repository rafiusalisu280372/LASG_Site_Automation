"""
Data models for MDA records and automation state.
Uses Pydantic v2 for validation.
"""

from enum import Enum
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, EmailStr, field_validator


class ProcessingStatus(str, Enum):
    """Status of MDA processing in automation workflow."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRY = "retry"
    SKIPPED = "skipped"


class MDARecord(BaseModel):
    """
    Core MDA data model with validation.
    Maps to Excel columns: Name, Acronym, Email
    """
    name: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Full name of Ministry/Department/Agency"
    )
    acronym: str = Field(
        ...,
        min_length=2,
        max_length=20,
        description="MDA acronym (e.g., LASRRA, LEIP)"
    )
    email: EmailStr = Field(
        ...,
        description="Contact email for MDA"
    )
    website_url: Optional[str] = Field(
        None,
        pattern=r"^https?://" if None else None,
        description="Optional: MDA website URL"
    )
    
    @field_validator('name', 'acronym', mode='before')
    @classmethod
    def strip_whitespace(cls, v):
        """Trim and normalize whitespace."""
        if isinstance(v, str):
            return v.strip()
        return v
    
    @field_validator('acronym', mode='before')
    @classmethod
    def uppercase_acronym(cls, v):
        """Convert acronym to uppercase."""
        if isinstance(v, str):
            return v.upper()
        return v
    
    @field_validator('name', mode='after')
    @classmethod
    def title_case_name(cls, v):
        """Convert name to title case."""
        return v.title() if v else v

    class Config:
        """Pydantic config."""
        str_strip_whitespace = True
        json_encoders = {
            EmailStr: lambda v: str(v),
        }

    def dict(self, **kwargs):
        """Override dict to handle EmailStr."""
        d = super().model_dump(**kwargs)
        if 'email' in d and hasattr(d['email'], '__str__'):
            d['email'] = str(d['email'])
        return d


class MDACheckpoint(BaseModel):
    """
    Checkpoint record for tracking MDA automation progress.
    One record per MDA per automation run.
    """
    mda_id: str = Field(
        ...,
        description="Unique identifier (email or acronym-based)"
    )
    mda_name: str = Field(...)
    mda_email: str = Field(...)
    status: ProcessingStatus = Field(
        default=ProcessingStatus.PENDING,
        description="Current processing status"
    )
    attempt_count: int = Field(
        default=0,
        ge=0,
        description="Number of automation attempts for this MDA"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="When this record was created"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Last update timestamp"
    )
    completed_at: Optional[datetime] = Field(
        None,
        description="Completion timestamp (if completed)"
    )
    error_message: Optional[str] = Field(
        None,
        max_length=1000,
        description="Error details if failed"
    )
    error_type: Optional[str] = Field(
        None,
        description="Error classification (e.g., 'network', 'validation', 'timeout')"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional tracking data (selector versions, form state, etc.)"
    )

    def mark_completed(self):
        """Mark as completed and set timestamp."""
        self.status = ProcessingStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def mark_failed(self, error_msg: str, error_type: str = "unknown"):
        """Mark as failed with error details."""
        self.status = ProcessingStatus.FAILED
        self.error_message = error_msg
        self.error_type = error_type
        self.updated_at = datetime.utcnow()

    def increment_attempt(self):
        """Increment attempt counter."""
        self.attempt_count += 1
        self.updated_at = datetime.utcnow()


class AutomationSession(BaseModel):
    """
    Metadata for an entire automation run session.
    """
    session_id: str = Field(
        ...,
        description="Unique session identifier (timestamp-based)"
    )
    excel_file: str = Field(
        ...,
        description="Path to source Excel file"
    )
    started_at: datetime = Field(
        default_factory=datetime.utcnow
    )
    ended_at: Optional[datetime] = Field(None)
    total_mdas: int = Field(..., ge=0)
    completed_count: int = Field(default=0, ge=0)
    failed_count: int = Field(default=0, ge=0)
    skipped_count: int = Field(default=0, ge=0)
    checkpoint_path: str = Field(
        ...,
        description="Path to checkpoint database"
    )
    config_path: Optional[str] = Field(
        None,
        description="Path to configuration YAML"
    )
    error_log: Dict[str, str] = Field(
        default_factory=dict,
        description="Map of failed MDA IDs to error summaries"
    )

    @property
    def success_rate(self) -> float:
        """Calculate success percentage."""
        total = self.completed_count + self.failed_count
        return (self.completed_count / total * 100) if total > 0 else 0.0

    @property
    def duration_seconds(self) -> Optional[float]:
        """Get session duration in seconds."""
        if self.ended_at:
            return (self.ended_at - self.started_at).total_seconds()
        return None

    def end_session(self):
        """Mark session as ended."""
        self.ended_at = datetime.utcnow()