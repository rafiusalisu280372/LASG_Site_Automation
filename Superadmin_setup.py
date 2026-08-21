"""
Main automation workflow for SuperAdmin MDA setup.
Orchestrates: browser, form population, verification, checkpoint updates.
"""

import asyncio
from typing import List, Dict, Optional
from datetime import datetime
import json

from ..core.logger import logger
from ..core.models import MDARecord, ProcessingStatus, AutomationSession
from ..core.checkpoint import CheckpointDB
from ..browser.browser_manager import BrowserManager
from ..browser.page_objects.superadmin_mda import SuperAdminMDAPage
from ..utils.retry import RetryConfig


class SuperAdminMDASetupWorkflow:
    """
    Automate SuperAdmin MDA creation workflow.
    
    Flow:
    1. Launch browser
    2. For each MDA record:
        a. Navigate to form
        b. Populate fields
        c. Submit
        d. Verify success
        e. Update checkpoint
    3. Generate report
    """
    
    def __init__(
        self,
        session_id: str,
        mda_records: List[MDARecord],
        checkpoint_db: CheckpointDB,
        headless: bool = True,
        retry_config: Optional[RetryConfig] = None,
        base_url: str = "https://admin.lasg.gov.ng",
    ):
        """
        Initialize workflow.
        
        Args:
            session_id: Unique session identifier
            mda_records: List of MDARecord objects to process
            checkpoint_db: CheckpointDB instance for state tracking
            headless: Run browser in headless mode
            retry_config: Retry configuration
            base_url: Base URL for the admin platform
        """
        self.session_id = session_id
        self.mda_records = mda_records
        self.checkpoint_db = checkpoint_db
        self.headless = headless
        self.retry_config = retry_config or RetryConfig.default()
        self.base_url = base_url
        
        self.browser_manager = BrowserManager(headless=headless, timeout=30000)
        self.page_object: Optional[SuperAdminMDAPage] = None
        
        # Session stats
        self.stats = {
            "total": len(mda_records),
            "completed": 0,
            "failed": 0,
            "pending": len(mda_records),
        }
        
        logger.info(
            f"Workflow initialized: session={session_id}, "
            f"mdas={len(mda_records)}, headless={headless}"
        )
    
    async def run(self) -> Dict:
        """
        Execute the automation workflow.
        
        Returns:
            Statistics dictionary
        """
        try:
            logger.info(f"Starting SuperAdmin MDA setup workflow (Session: {self.session_id})")
            
            # Launch browser
            await self.browser_manager.launch()
            await self.browser_manager.create_context()
            await self.browser_manager.new_page()
            
            # Initialize page object
            self.page_object = SuperAdminMDAPage(
                self.browser_manager.page,
                base_url=self.base_url
            )
            
            # Process each MDA
            for idx, mda in enumerate(self.mda_records, 1):
                try:
                    logger.info(
                        f"[{idx}/{len(self.mda_records)}] Processing: {mda.name}"
                    )
                    
                    success = await self._process_mda(mda)
                    
                    if success:
                        self.checkpoint_db.update_checkpoint(
                            self.session_id,
                            mda.email,
                            ProcessingStatus.COMPLETED
                        )
                        self.stats["completed"] += 1
                        self.stats["pending"] -= 1
                    else:
                        self.checkpoint_db.update_checkpoint(
                            self.session_id,
                            mda.email,
                            ProcessingStatus.FAILED,
                            error_msg="Form submission verification failed",
                            error_type="verification"
                        )
                        self.stats["failed"] += 1
                        self.stats["pending"] -= 1
                    
                    # Brief pause between submissions
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    logger.error(f"Unexpected error processing {mda.name}: {e}")
                    self.checkpoint_db.update_checkpoint(
                        self.session_id,
                        mda.email,
                        ProcessingStatus.FAILED,
                        error_msg=str(e),
                        error_type="exception"
                    )
                    self.stats["failed"] += 1
                    self.stats["pending"] -= 1
        
        finally:
            # Cleanup
            await self.browser_manager.close_browser()
            self.checkpoint_db.end_session(self.session_id)
            
            logger.info(
                f"Workflow completed: Completed={self.stats['completed']}, "
                f"Failed={self.stats['failed']}, Pending={self.stats['pending']}"
            )
        
        return self.stats
    
    async def _process_mda(self, mda: MDARecord) -> bool:
        """
        Process a single MDA record.
        
        Args:
            mda: MDARecord to process
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Navigate to form
            await self.page_object.navigate()
            
            # Populate form
            await self.page_object.populate_mda(mda)
            
            # Submit and verify
            success = await self.page_object.submit_and_verify(mda)
            
            if success:
                logger.info(f"✓ MDA created: {mda.name}")
            else:
                logger.warning(f"✗ MDA creation failed: {mda.name}")
            
            return success
        
        except Exception as e:
            logger.error(f"Error processing MDA {mda.name}: {e}")
            return False


# Synchronous wrapper for CLI
class SyncWorkflow:
    """Synchronous wrapper around async workflow."""
    
    def __init__(
        self,
        session_id: str,
        mda_records: List[MDARecord],
        checkpoint_db: CheckpointDB,
        headless: bool = True,
        base_url: str = "https://admin.lasg.gov.ng",
    ):
        """Initialize sync workflow."""
        self.workflow = SuperAdminMDASetupWorkflow(
            session_id=session_id,
            mda_records=mda_records,
            checkpoint_db=checkpoint_db,
            headless=headless,
            base_url=base_url,
        )
    
    def run(self) -> Dict:
        """Run workflow synchronously."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self.workflow.run())
        finally:
            loop.close()