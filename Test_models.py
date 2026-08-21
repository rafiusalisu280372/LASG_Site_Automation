"""
Tests for Pydantic models and data validation.
"""

import pytest
from pydantic import ValidationError

from ..core import MDARecord, ProcessingStatus, MDACheckpoint


class TestMDARecord:
    """Test MDA record validation."""
    
    def test_valid_record(self):
        """Test creating a valid MDA record."""
        record = MDARecord(
            name="Lagos State Health Service",
            acronym="LASHS",
            email="contact@lashs.gov.ng",
        )
        assert record.name == "Lagos State Health Service"
        assert record.acronym == "LASHS"
        assert record.email == "contact@lashs.gov.ng"
    
    def test_acronym_normalization(self):
        """Test acronym is converted to uppercase."""
        record = MDARecord(
            name="Test Agency",
            acronym="lashs",
            email="test@test.gov.ng",
        )
        assert record.acronym == "LASHS"
    
    def test_name_title_case(self):
        """Test name is converted to title case."""
        record = MDARecord(
            name="lagos state health service",
            acronym="LASHS",
            email="test@test.gov.ng",
        )
        assert record.name == "Lagos State Health Service"
    
    def test_whitespace_trimming(self):
        """Test whitespace is trimmed."""
        record = MDARecord(
            name="  Lagos Health  ",
            acronym="  LH  ",
            email="test@test.gov.ng",
        )
        assert record.name == "Lagos Health"
        assert record.acronym == "LH"
    
    def test_invalid_email(self):
        """Test that invalid email raises validation error."""
        with pytest.raises(ValidationError):
            MDARecord(
                name="Test Agency",
                acronym="TA",
                email="invalid-email",
            )
    
    def test_missing_required_field(self):
        """Test that missing required fields raise error."""
        with pytest.raises(ValidationError):
            MDARecord(
                name="Test Agency",
                acronym="TA",
                # email missing
            )
    
    def test_empty_name(self):
        """Test that empty name raises error."""
        with pytest.raises(ValidationError):
            MDARecord(
                name="",
                acronym="TA",
                email="test@test.gov.ng",
            )


class TestMDACheckpoint:
    """Test checkpoint model."""
    
    def test_checkpoint_creation(self):
        """Test creating a checkpoint."""
        checkpoint = MDACheckpoint(
            mda_id="test@test.gov.ng",
            mda_name="Test Agency",
            mda_email="test@test.gov.ng",
        )
        assert checkpoint.status == ProcessingStatus.PENDING
        assert checkpoint.attempt_count == 0
    
    def test_mark_completed(self):
        """Test marking checkpoint as completed."""
        checkpoint = MDACheckpoint(
            mda_id="test@test.gov.ng",
            mda_name="Test Agency",
            mda_email="test@test.gov.ng",
        )
        checkpoint.mark_completed()
        
        assert checkpoint.status == ProcessingStatus.COMPLETED
        assert checkpoint.completed_at is not None
    
    def test_mark_failed(self):
        """Test marking checkpoint as failed."""
        checkpoint = MDACheckpoint(
            mda_id="test@test.gov.ng",
            mda_name="Test Agency",
            mda_email="test@test.gov.ng",
        )
        checkpoint.mark_failed("Network timeout", "timeout")
        
        assert checkpoint.status == ProcessingStatus.FAILED
        assert checkpoint.error_message == "Network timeout"
        assert checkpoint.error_type == "timeout"
    
    def test_increment_attempt(self):
        """Test incrementing attempt counter."""
        checkpoint = MDACheckpoint(
            mda_id="test@test.gov.ng",
            mda_name="Test Agency",
            mda_email="test@test.gov.ng",
        )
        assert checkpoint.attempt_count == 0
        
        checkpoint.increment_attempt()
        assert checkpoint.attempt_count == 1
        
        checkpoint.increment_attempt()
        assert checkpoint.attempt_count == 2