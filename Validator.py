"""
Data validation utilities.
Supplementary validation beyond Pydantic models.
"""

import re
from typing import Tuple
from email_validator import validate_email, EmailNotValidError

from ..core.logger import logger


class EmailValidator:
    """Email validation with detailed feedback."""
    
    @staticmethod
    def is_valid(email: str) -> Tuple[bool, str]:
        """
        Validate email address.
        
        Args:
            email: Email address to validate
            
        Returns:
            Tuple of (is_valid, message)
        """
        if not email or not email.strip():
            return False, "Email is empty"
        
        email = email.strip()
        
        try:
            # Validate and normalize
            valid_email = validate_email(email, check_deliverability=False)
            return True, valid_email.email
        except EmailNotValidError as e:
            return False, str(e)
    
    @staticmethod
    def is_government_email(email: str) -> bool:
        """
        Check if email appears to be a government email.
        
        Args:
            email: Email address to check
            
        Returns:
            True if domain appears to be government-related
        """
        govt_patterns = [
            r"@(.*)?\.gov\.ng$",
            r"@lasg\.",
            r"@lagos\.",
        ]
        
        email_lower = email.lower()
        return any(re.search(pattern, email_lower) for pattern in govt_patterns)


class AcronymValidator:
    """Acronym validation."""
    
    @staticmethod
    def is_valid(acronym: str) -> Tuple[bool, str]:
        """
        Validate MDA acronym.
        
        Args:
            acronym: Acronym to validate
            
        Returns:
            Tuple of (is_valid, message)
        """
        if not acronym or not acronym.strip():
            return False, "Acronym is empty"
        
        acronym = acronym.strip().upper()
        
        if len(acronym) < 2:
            return False, "Acronym too short (min 2 chars)"
        
        if len(acronym) > 20:
            return False, "Acronym too long (max 20 chars)"
        
        if not re.match(r"^[A-Z0-9\-]+$", acronym):
            return False, "Acronym must contain only letters, numbers, and hyphens"
        
        return True, acronym


class NameValidator:
    """Organization name validation."""
    
    @staticmethod
    def is_valid(name: str) -> Tuple[bool, str]:
        """
        Validate MDA/organization name.
        
        Args:
            name: Name to validate
            
        Returns:
            Tuple of (is_valid, message)
        """
        if not name or not name.strip():
            return False, "Name is empty"
        
        name = name.strip()
        
        if len(name) < 2:
            return False, "Name too short (min 2 chars)"
        
        if len(name) > 200:
            return False, "Name too long (max 200 chars)"
        
        # Allow letters, numbers, spaces, and common punctuation
        if not re.match(r"^[a-zA-Z0-9\s\-\(\)&,'\.]+$", name):
            return False, "Name contains invalid characters"
        
        return True, name