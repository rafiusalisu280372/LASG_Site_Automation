"""
Data normalization: deduplication, cleaning, and validation.
Ensures data quality before automation begins.
"""

from typing import List, Dict, Tuple
from collections import defaultdict

from ..core.logger import logger
from ..core.models import MDARecord


class DataNormalizer:
    """Normalize, deduplicate, and validate MDA records."""
    
    def __init__(self):
        """Initialize normalizer."""
        self.duplicates: Dict[str, List[MDARecord]] = defaultdict(list)
        self.validation_errors: List[str] = []
    
    def deduplicate(self, records: List[MDARecord]) -> Tuple[List[MDARecord], Dict[str, int]]:
        """
        Remove duplicates, keeping first occurrence.
        Identifies duplicates by email (unique identifier).
        
        Args:
            records: List of MDARecord objects
            
        Returns:
            Tuple of (deduplicated records, duplicate summary)
        """
        seen = set()
        unique_records = []
        duplicate_count = defaultdict(int)
        
        for record in records:
            if record.email not in seen:
                unique_records.append(record)
                seen.add(record.email)
            else:
                duplicate_count[record.email] += 1
                self.duplicates[record.email].append(record)
        
        if duplicate_count:
            logger.warning(
                f"Found {sum(duplicate_count.values())} duplicate records "
                f"across {len(duplicate_count)} unique emails. "
                f"Keeping first occurrence of each."
            )
            for email, count in sorted(duplicate_count.items(), key=lambda x: -x[1])[:5]:
                logger.debug(f"  Duplicate: {email} ({count} extra)")
        
        return unique_records, dict(duplicate_count)
    
    def validate_records(self, records: List[MDARecord]) -> Tuple[List[MDARecord], List[Dict]]:
        """
        Validate record integrity and consistency.
        
        Args:
            records: List of MDARecord objects
            
        Returns:
            Tuple of (valid records, list of validation issues)
        """
        valid_records = []
        issues = []
        
        for i, record in enumerate(records):
            record_issues = []
            
            # Check for empty critical fields
            if not record.name or not record.name.strip():
                record_issues.append("Empty name")
            
            if not record.acronym or not record.acronym.strip():
                record_issues.append("Empty acronym")
            
            if not record.email or not record.email.strip():
                record_issues.append("Empty email")
            
            # Check field lengths
            if len(record.name) > 200:
                record_issues.append(f"Name too long ({len(record.name)} chars, max 200)")
            
            if len(record.acronym) > 20:
                record_issues.append(f"Acronym too long ({len(record.acronym)} chars, max 20)")
            
            if record_issues:
                issues.append({
                    "index": i,
                    "record": record.model_dump(),
                    "issues": record_issues
                })
            else:
                valid_records.append(record)
        
        if issues:
            logger.warning(f"Found {len(issues)} records with validation issues")
            for issue in issues[:5]:  # Log first 5
                logger.debug(f"  Row {issue['index']}: {', '.join(issue['issues'])}")
        
        return valid_records, issues
    
    def normalize_batch(self, records: List[MDARecord]) -> Tuple[List[MDARecord], Dict]:
        """
        Full normalization pipeline: deduplicate → validate → sort.
        
        Args:
            records: Raw list of MDARecord objects
            
        Returns:
            Tuple of (normalized records, stats dictionary)
        """
        logger.info(f"Starting normalization of {len(records)} records")
        
        stats = {
            "input_count": len(records),
            "duplicates_removed": 0,
            "invalid_records": 0,
            "output_count": 0,
        }
        
        # Step 1: Deduplicate
        unique_records, duplicate_count = self.deduplicate(records)
        stats["duplicates_removed"] = sum(duplicate_count.values())
        
        # Step 2: Validate
        valid_records, validation_issues = self.validate_records(unique_records)
        stats["invalid_records"] = len(validation_issues)
        
        # Step 3: Sort (by name for consistency)
        valid_records.sort(key=lambda r: r.name.lower())
        stats["output_count"] = len(valid_records)
        
        logger.info(
            f"Normalization complete: {stats['input_count']} input → "
            f"{stats['duplicates_removed']} duplicates removed → "
            f"{stats['invalid_records']} invalid → "
            f"{stats['output_count']} valid records"
        )
        
        return valid_records, stats