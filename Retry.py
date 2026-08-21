"""
Intelligent retry logic with exponential backoff.
Uses Tenacity for production-grade retry handling.
"""

import asyncio
from typing import Callable, TypeVar, Coroutine, Any, Optional
from functools import wraps
from tenacity import (
    retry,
    retry_if_exception_type,
    wait_exponential,
    stop_after_attempt,
    before_log,
    after_log,
)

from ..core.logger import logger

F = TypeVar('F', bound=Callable)


# Exceptions that should trigger retries
RETRYABLE_EXCEPTIONS = (
    TimeoutError,
    ConnectionError,
    OSError,
    IOError,
)


def retry_on_network_error(
    max_attempts: int = 3,
    base_wait: int = 2,
    max_wait: int = 60
) -> Callable:
    """
    Retry decorator for async functions on network errors.
    Uses exponential backoff.
    
    Args:
        max_attempts: Maximum retry attempts
        base_wait: Base wait time in seconds
        max_wait: Maximum wait time between retries
        
    Example:
        @retry_on_network_error(max_attempts=3)
        async def flaky_operation():
            ...
    """
    def decorator(func: Callable) -> Callable:
        @retry(
            retry=retry_if_exception_type(RETRYABLE_EXCEPTIONS),
            wait=wait_exponential(multiplier=base_wait, max=max_wait),
            stop=stop_after_attempt(max_attempts),
            before=before_log(logger, "debug"),
            after=after_log(logger, "info"),
            reraise=True
        )
        async def async_wrapper(*args, **kwargs):
            return await func(*args, **kwargs)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            if asyncio.iscoroutinefunction(func):
                return async_wrapper(*args, **kwargs)
            return func(*args, **kwargs)
        
        return sync_wrapper
    
    return decorator


def retry_on_assertion(
    max_attempts: int = 3,
    base_wait: int = 1,
) -> Callable:
    """
    Retry on assertion failures (e.g., element not found).
    Shorter wait than network retries.
    
    Args:
        max_attempts: Maximum retry attempts
        base_wait: Base wait time in seconds
    """
    def decorator(func: Callable) -> Callable:
        @retry(
            retry=retry_if_exception_type((AssertionError, TimeoutError)),
            wait=wait_exponential(multiplier=base_wait, max=30),
            stop=stop_after_attempt(max_attempts),
            reraise=True
        )
        async def async_wrapper(*args, **kwargs):
            return await func(*args, **kwargs)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            if asyncio.iscoroutinefunction(func):
                return async_wrapper(*args, **kwargs)
            return func(*args, **kwargs)
        
        return sync_wrapper
    
    return decorator


class RetryConfig:
    """Configuration for retry behavior."""
    
    def __init__(
        self,
        max_attempts: int = 3,
        network_retry_base: int = 2,
        network_retry_max: int = 60,
        element_retry_base: int = 1,
        element_retry_max: int = 30,
    ):
        """Initialize retry configuration."""
        self.max_attempts = max_attempts
        self.network_retry_base = network_retry_base
        self.network_retry_max = network_retry_max
        self.element_retry_base = element_retry_base
        self.element_retry_max = element_retry_max
    
    @staticmethod
    def default() -> "RetryConfig":
        """Get default retry configuration."""
        return RetryConfig(
            max_attempts=3,
            network_retry_base=2,
            network_retry_max=60,
            element_retry_base=1,
            element_retry_max=30,
        )