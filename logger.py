"""
Structured logging setup using loguru.
All automation events logged with context and traceability.
"""

import sys
from pathlib import Path
from loguru import logger as loguru_logger


def setup_logger(name: str = "mda_automation"):
    """
    Configure loguru with file and console handlers.
    
    Args:
        name: Logger name/module identifier
        
    Returns:
        Configured logger instance
    """
    # Create logs directory if it doesn't exist
    log_dir = Path("./logs")
    log_dir.mkdir(exist_ok=True)
    
    # Remove default handler
    loguru_logger.remove()
    
    # Console handler - INFO and above
    loguru_logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
        level="INFO",
        colorize=True,
    )
    
    # File handler - DEBUG and above (detailed logging for debugging)
    loguru_logger.add(
        log_dir / "mda_automation.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
        level="DEBUG",
        rotation="500 MB",  # Rotate when file reaches 500MB
        retention="7 days",  # Keep 7 days of logs
    )
    
    # Error file handler - errors only
    loguru_logger.add(
        log_dir / "mda_automation_errors.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}\n{extra}",
        level="ERROR",
        rotation="500 MB",
    )
    
    return loguru_logger.bind(module=name)


# Export configured logger
logger = setup_logger()