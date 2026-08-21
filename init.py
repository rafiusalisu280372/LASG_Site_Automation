"""
LASG MDA Automation Framework
Enterprise-grade Playwright automation for Lagos State Government MDA setup.

Version: 2.0.0
Phases: 1-7 (Phase 2: SuperAdmin MDA Setup)
"""

__version__ = "2.0.0"
__author__ = "Rafiu - Lagos State Government"
__license__ = "MIT"

from .core.logger import setup_logger

# Initialize logging
logger = setup_logger(__name__)


"""Core module: Models, logging, checkpointing."""

from .models import MDARecord, MDACheckpoint, ProcessingStatus, AutomationSession
from .logger import logger, setup_logger
from .checkpoint import CheckpointDB

__all__ = [
    "MDARecord",
    "MDACheckpoint",
    "ProcessingStatus",
    "AutomationSession",
    "logger",
    "setup_logger",
    "CheckpointDB",
]


"""Ingestion module: Excel reading and data normalization."""

from .excel_reader import ExcelReader
from .normalizer import DataNormalizer

__all__ = ["ExcelReader", "DataNormalizer"]

"""Browser module: Playwright management and page objects."""

from .browser_manager import BrowserManager, SyncBrowserManager
from .page_objects.superadmin_mda import SuperAdminMDAPage

__all__ = ["BrowserManager", "SyncBrowserManager", "SuperAdminMDAPage"]


"""Page objects for form interactions."""

from .superadmin_mda import SuperAdminMDAPage

__all__ = ["SuperAdminMDAPage"]


"""Utility modules: validation, retry logic."""

from .validators import EmailValidator, AcronymValidator, NameValidator
from .retry import retry_on_network_error, retry_on_assertion, RetryConfig

__all__ = [
    "EmailValidator",
    "AcronymValidator",
    "NameValidator",
    "retry_on_network_error",
    "retry_on_assertion",
    "RetryConfig",
]

"""Workflow orchestration modules."""

from .superadmin_setup import SuperAdminMDASetupWorkflow, SyncWorkflow

__all__ = ["SuperAdminMDASetupWorkflow", "SyncWorkflow"]


"""Reporting module: HTML and JSON report generation."""

from .report import ReportGenerator

__all__ = ["ReportGenerator"]