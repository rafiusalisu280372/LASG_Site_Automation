"""
Page Object Model for SuperAdmin MDA creation workflow.
Abstracts form interactions and selector management.
"""

from typing import Optional, Dict, Any
from playwright.async_api import Page, expect
import asyncio

from ...core.logger import logger
from ...core.models import MDARecord


class SuperAdminMDAPage:
    """
    Page object for SuperAdmin MDA creation form.
    All form interactions abstracted here for maintainability.
    """
    
    # Form selectors (configurable via YAML in Phase 3)
    # These are example selectors - adjust based on actual LASG WebKit CMS form
    SELECTORS = {
        "mda_name_input": "#mda-name-input",
        "mda_acronym_input": "#mda-acronym-input",
        "mda_email_input": "#mda-email-input",
        "submit_button": "button[type='submit']",
        "success_message": ".alert-success",
        "error_message": ".alert-danger",
        "form_container": "#mda-creation-form",
    }
    
    def __init__(self, page: Page, base_url: str = "https://admin.lasg.gov.ng"):
        """
        Initialize page object.
        
        Args:
            page: Playwright Page instance
            base_url: Base URL for MDA creation form
        """
        self.page = page
        self.base_url = base_url
        self.mda_creation_url = f"{base_url}/admin/mdas/create"
        logger.debug(f"SuperAdminMDAPage initialized for {self.base_url}")
    
    async def navigate(self) -> None:
        """
        Navigate to MDA creation page.
        
        Raises:
            TimeoutError: If page fails to load
        """
        try:
            await self.page.goto(self.mda_creation_url, wait_until="networkidle")
            logger.debug(f"Navigated to MDA creation page: {self.mda_creation_url}")
        except Exception as e:
            logger.error(f"Failed to navigate to MDA creation page: {e}")
            raise
    
    async def fill_mda_name(self, name: str) -> None:
        """
        Fill MDA name field.
        
        Args:
            name: MDA full name
        """
        try:
            await self.page.fill(self.SELECTORS["mda_name_input"], name)
            logger.debug(f"Filled MDA name: {name}")
        except Exception as e:
            logger.error(f"Failed to fill MDA name: {e}")
            raise
    
    async def fill_mda_acronym(self, acronym: str) -> None:
        """
        Fill MDA acronym field.
        
        Args:
            acronym: MDA acronym/code
        """
        try:
            await self.page.fill(self.SELECTORS["mda_acronym_input"], acronym)
            logger.debug(f"Filled MDA acronym: {acronym}")
        except Exception as e:
            logger.error(f"Failed to fill MDA acronym: {e}")
            raise
    
    async def fill_mda_email(self, email: str) -> None:
        """
        Fill MDA email field.
        
        Args:
            email: MDA contact email
        """
        try:
            await self.page.fill(self.SELECTORS["mda_email_input"], email)
            logger.debug(f"Filled MDA email: {email}")
        except Exception as e:
            logger.error(f"Failed to fill MDA email: {e}")
            raise
    
    async def populate_mda(self, mda: MDARecord) -> None:
        """
        Populate all MDA fields from a record.
        
        Args:
            mda: MDARecord instance with name, acronym, email
        """
        await self.fill_mda_name(mda.name)
        await self.fill_mda_acronym(mda.acronym)
        await self.fill_mda_email(mda.email)
        logger.info(f"Populated form for MDA: {mda.name}")
    
    async def submit_form(self) -> None:
        """
        Submit the form.
        
        Raises:
            TimeoutError: If submit button not found or click times out
        """
        try:
            await self.page.click(self.SELECTORS["submit_button"])
            logger.debug("Form submitted")
        except Exception as e:
            logger.error(f"Failed to submit form: {e}")
            raise
    
    async def wait_for_success(self, timeout: int = 10000) -> bool:
        """
        Wait for success message to appear.
        
        Args:
            timeout: Timeout in milliseconds
            
        Returns:
            True if success message appears, False otherwise
        """
        try:
            await self.page.wait_for_selector(
                self.SELECTORS["success_message"],
                timeout=timeout
            )
            logger.debug("Success message detected")
            return True
        except Exception:
            logger.warning("Success message not detected within timeout")
            return False
    
    async def wait_for_error(self, timeout: int = 5000) -> Optional[str]:
        """
        Wait for and extract error message.
        
        Args:
            timeout: Timeout in milliseconds
            
        Returns:
            Error message text if present, None otherwise
        """
        try:
            await self.page.wait_for_selector(
                self.SELECTORS["error_message"],
                timeout=timeout
            )
            error_text = await self.page.text_content(self.SELECTORS["error_message"])
            logger.warning(f"Error message detected: {error_text}")
            return error_text
        except Exception:
            return None
    
    async def submit_and_verify(self, mda: MDARecord, success_timeout: int = 10000) -> bool:
        """
        Submit form and verify success or failure.
        
        Args:
            mda: MDA record being submitted
            success_timeout: Timeout for success message in milliseconds
            
        Returns:
            True if submission successful, False if failed
        """
        try:
            await self.submit_form()
            
            # Race: wait for either success or error message
            success = await asyncio.wait_for(
                self._wait_for_result(success_timeout),
                timeout=success_timeout / 1000 + 2
            )
            
            if success:
                logger.info(f"MDA created successfully: {mda.name}")
            else:
                error_msg = await self.wait_for_error()
                logger.error(f"MDA creation failed: {error_msg or 'unknown error'}")
            
            return success
        except asyncio.TimeoutError:
            logger.error(f"Timeout waiting for form submission result for {mda.name}")
            return False
        except Exception as e:
            logger.error(f"Error during form submission: {e}")
            return False
    
    async def _wait_for_result(self, timeout: int) -> bool:
        """
        Internal: wait for success or error (whichever comes first).
        
        Returns:
            True if success, False if error
        """
        try:
            # Try success first with shorter timeout
            try:
                await self.page.wait_for_selector(
                    self.SELECTORS["success_message"],
                    timeout=timeout
                )
                return True
            except:
                pass
            
            # Then check for error
            error = await self.wait_for_error(timeout // 2)
            return error is None
        except:
            return False
    
    async def clear_form(self) -> None:
        """Clear all form fields for next entry."""
        try:
            await self.page.fill(self.SELECTORS["mda_name_input"], "")
            await self.page.fill(self.SELECTORS["mda_acronym_input"], "")
            await self.page.fill(self.SELECTORS["mda_email_input"], "")
            logger.debug("Form cleared")
        except Exception as e:
            logger.warning(f"Failed to clear form: {e}")
    
    async def get_page_title(self) -> str:
        """Get current page title for verification."""
        return await self.page.title()