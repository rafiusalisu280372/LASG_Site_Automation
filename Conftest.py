"""
Pytest configuration and shared fixtures for tests.
"""

import pytest
import tempfile
from pathlib import Path
from datetime import datetime

from ..core import MDARecord, CheckpointDB
from ..ingestion import ExcelReader


@pytest.fixture
def sample_mda_records():
    """Provide sample MDA records for testing."""
    return [
        MDARecord(
            name="Lagos State Health Service Management Agency",
            acronym="LASHMA",
            email="lassha@lasg.gov.ng",
        ),
        MDARecord(
            name="Lagos Education Intelligence Platform",
            acronym="LEIP",
            email="leip@lasg.gov.ng",
        ),
        MDARecord(
            name="Lagos Resident Registration Agency",
            acronym="LASRRA",
            email="lasrra@lasg.gov.ng",
        ),
    ]


@pytest.fixture
def temp_checkpoint_db():
    """Provide a temporary checkpoint database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_checkpoints.db"
        db = CheckpointDB(str(db_path))
        yield db


@pytest.fixture
def session_id():
    """Provide a test session ID."""
    return f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"