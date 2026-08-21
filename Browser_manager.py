"""
Browser management for Playwright automation.
Handles browser initialization, context setup, and lifecycle.
"""

import asyncio
from typing import Optional, Dict, Any
from playwright.async_api import async_playwright, Browser, BrowserContext, Page

from ..core.logger import logger


class BrowserManager:
    """Manage Playwright browser instances and contexts."""
    
    def __init__(self, headless: bool = True, timeout: int = 30000):
        """
        Initialize browser manager.
        
        Args:
            headless: Run in headless mode (no GUI)
            timeout: Default navigation timeout in milliseconds
        """
        self.headless = headless
        self.timeout = timeout
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        
        logger.info(f"BrowserManager initialized (headless={headless}, timeout={timeout}ms)")
    
    async def launch(self) -> Browser:
        """
        Launch browser instance.
        
        Returns:
            Playwright Browser instance
        """
        if self.browser:
            logger.warning("Browser already launched")
            return self.browser
        
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                ]
            )
            logger.info("Browser launched successfully")
            return self.browser
        except Exception as e:
            logger.error(f"Failed to launch browser: {e}")
            raise
    
    async def create_context(self, **kwargs) -> BrowserContext:
        """
        Create a new browser context.
        
        Args:
            **kwargs: Additional context options (viewport, locale, etc.)
            
        Returns:
            BrowserContext instance
        """
        if not self.browser:
            await self.launch()
        
        context_args = {
            "viewport": {"width": 1280, "height": 720},
            "locale": "en-US",
            "timezone_id": "Africa/Lagos",
            **kwargs
        }
        
        try:
            self.context = await self.browser.new_context(**context_args)
            logger.debug("Browser context created")
            return self.context
        except Exception as e:
            logger.error(f"Failed to create context: {e}")
            raise
    
    async def new_page(self) -> Page:
        """
        Create a new page in the context.
        
        Returns:
            Page instance
        """
        if not self.context:
            await self.create_context()
        
        try:
            self.page = await self.context.new_page()
            self.page.set_default_timeout(self.timeout)
            logger.debug("New page created")
            return self.page
        except Exception as e:
            logger.error(f"Failed to create page: {e}")
            raise
    
    async def goto(self, url: str) -> None:
        """
        Navigate to URL.
        
        Args:
            url: Target URL
        """
        if not self.page:
            await self.new_page()
        
        try:
            await self.page.goto(url, wait_until="networkidle")
            logger.debug(f"Navigated to: {url}")
        except Exception as e:
            logger.error(f"Navigation failed to {url}: {e}")
            raise
    
    async def close_page(self) -> None:
        """Close current page."""
        if self.page:
            await self.page.close()
            self.page = None
            logger.debug("Page closed")
    
    async def close_context(self) -> None:
        """Close current context."""
        if self.context:
            await self.context.close()
            self.context = None
            logger.debug("Context closed")
    
    async def close_browser(self) -> None:
        """Close browser instance."""
        if self.page:
            await self.close_page()
        if self.context:
            await self.close_context()
        if self.browser:
            await self.browser.close()
            self.browser = None
        if self.playwright:
            await self.playwright.stop()
        logger.info("Browser closed")


class SyncBrowserManager:
    """
    Synchronous wrapper around async BrowserManager.
    Convenient for non-async code (e.g., Typer CLI).
    """
    
    def __init__(self, headless: bool = True, timeout: int = 30000):
        """Initialize sync browser manager."""
        self.manager = BrowserManager(headless=headless, timeout=timeout)
        self._loop: Optional[asyncio.AbstractEventLoop] = None
    
    def _get_loop(self):
        """Get or create event loop."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        return loop
    
    def launch(self) -> None:
        """Launch browser."""
        loop = self._get_loop()
        loop.run_until_complete(self.manager.launch())
    
    def create_context(self, **kwargs) -> None:
        """Create context."""
        loop = self._get_loop()
        loop.run_until_complete(self.manager.create_context(**kwargs))
    
    def new_page(self) -> Page:
        """Create new page."""
        loop = self._get_loop()
        return loop.run_until_complete(self.manager.new_page())
    
    def goto(self, url: str) -> None:
        """Navigate to URL."""
        loop = self._get_loop()
        loop.run_until_complete(self.manager.goto(url))
    
    def close(self) -> None:
        """Close browser."""
        loop = self._get_loop()
        loop.run_until_complete(self.manager.close_browser())
    
    @property
    def page(self) -> Optional[Page]:
        """Get current page."""
        return self.manager.page