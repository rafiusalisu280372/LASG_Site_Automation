"""
Tests for data ingestion pipeline.
"""

import pytest
import tempfile
from pathlib import Path
import openpyxl

from ..core import MDARecord
from ..ingestion import DataNormalizer


@pytest.fixture
def sample_excel_file():
    """Create a temporary Excel file with sample MDA data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "test_mdas.xlsx"
        
        # Create workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        
        # Headers
        ws['A1'] = 'Name'
        ws['B1'] = 'Acronym'
        ws['C1'] = 'Email'
        
        # Sample data
        data = [
            ['Lagos State Health Service', 'LASHS', 'lashs@lasg.gov.ng'],
            ['Lagos Education Platform', 'LEIP', 'leip@lasg.gov.ng'],
            ['Lagos Resident Registry', 'LASRRA', 'lasrra@lasg.gov.ng'],
            # Duplicate
            ['Lagos State Health Service', 'LASHS', 'lashs@lasg.gov.ng'],
        ]
        
        for idx, row in enumerate(data, start=2):
            ws[f'A{idx}'] = row[0]
            ws[f'B{idx}'] = row[1]
            ws[f'C{idx}'] = row[2]
        
        wb.save(excel_path)
        yield excel_path


class TestDataNormalizer:
    """Test data normalization pipeline."""
    
    def test_deduplicate(self):
        """Test duplicate removal."""
        records = [
            MDARecord(
                name="Agency A",
                acronym="AA",
                email="a@test.gov.ng",
            ),
            MDARecord(
                name="Agency B",
                acronym="BB",
                email="b@test.gov.ng",
            ),
            # Duplicate of A
            MDARecord(
                name="Agency A",
                acronym="AA",
                email="a@test.gov.ng",
            ),
        ]
        
        normalizer = DataNormalizer()
        unique, dups = normalizer.deduplicate(records)
        
        assert len(unique) == 2
        assert len(dups) == 1
        assert "a@test.gov.ng" in dups
    
    def test_validate_records(self):
        """Test record validation."""
        records = [
            MDARecord(
                name="Valid Agency",
                acronym="VA",
                email="valid@test.gov.ng",
            ),
            MDARecord(
                name="X",  # Too short
                acronym="XX",
                email="short@test.gov.ng",
            ),
        ]
        
        normalizer = DataNormalizer()
        valid, issues = normalizer.validate_records(records)
        
        assert len(valid) == 1
        assert len(issues) == 1
    
    def test_full_normalization(self):
        """Test complete normalization pipeline."""
        records = [
            MDARecord(
                name="  agency one  ",
                acronym="ao",
                email="one@test.gov.ng",
            ),
            MDARecord(
                name="Agency Two",
                acronym="AT",
                email="two@test.gov.ng",
            ),
            # Duplicate
            MDARecord(
                name="Agency One",
                acronym="AO",
                email="one@test.gov.ng",
            ),
        ]
        
        normalizer = DataNormalizer()
        normalized, stats = normalizer.normalize_batch(records)
        
        assert stats["input_count"] == 3
        assert stats["duplicates_removed"] == 1
        assert stats["output_count"] == 2
        
        # Check sorting
        assert normalized[0].name < normalized[1].name