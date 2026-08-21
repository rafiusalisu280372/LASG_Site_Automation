"""
Excel file reader for MDA data ingestion.
Handles multiple sheets, column mapping, and data extraction.
"""

from pathlib import Path
from typing import List, Dict, Optional, Tuple
import pandas as pd

from ..core.logger import logger
from ..core.models import MDARecord


class ExcelReader:
    """Read and parse MDA data from Excel files."""
    
    # Column name mappings (flexible column name handling)
    COLUMN_ALIASES = {
        "name": ["name", "mda_name", "agency_name", "organization", "ministry"],
        "acronym": ["acronym", "code", "short_name", "mda_code"],
        "email": ["email", "contact_email", "email_address"],
        "website_url": ["website", "url", "website_url", "website_address"],
    }
    
    def __init__(self, excel_path: str):
        """
        Initialize Excel reader.
        
        Args:
            excel_path: Path to Excel file (.xlsx or .xls)
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file is not a valid Excel file
        """
        self.excel_path = Path(excel_path)
        
        if not self.excel_path.exists():
            raise FileNotFoundError(f"Excel file not found: {excel_path}")
        
        if self.excel_path.suffix not in ['.xlsx', '.xls']:
            raise ValueError(f"File must be .xlsx or .xls, got: {self.excel_path.suffix}")
        
        logger.info(f"Excel reader initialized: {self.excel_path}")
    
    def read_sheet(self, sheet_name: str = 0) -> Tuple[pd.DataFrame, str]:
        """
        Read data from a single sheet.
        
        Args:
            sheet_name: Sheet name or index (default: 0 for first sheet)
            
        Returns:
            Tuple of (DataFrame, actual sheet name used)
            
        Raises:
            ValueError: If sheet doesn't exist
        """
        try:
            df = pd.read_excel(self.excel_path, sheet_name=sheet_name)
            sheet_label = sheet_name if isinstance(sheet_name, str) else f"Sheet {sheet_name}"
            logger.info(f"Read sheet '{sheet_label}': {len(df)} rows, {len(df.columns)} columns")
            return df, str(sheet_label)
        except Exception as e:
            logger.error(f"Failed to read sheet {sheet_name}: {e}")
            raise ValueError(f"Cannot read sheet '{sheet_name}': {e}")
    
    def list_sheets(self) -> List[str]:
        """Get list of available sheet names."""
        xl_file = pd.ExcelFile(self.excel_path)
        return xl_file.sheet_names
    
    def _find_column(self, df: pd.DataFrame, field_name: str) -> Optional[str]:
        """
        Find column in DataFrame matching a field name (flexible matching).
        
        Args:
            df: DataFrame to search
            field_name: Field name (e.g., 'name', 'email')
            
        Returns:
            Actual column name if found, None otherwise
        """
        aliases = self.COLUMN_ALIASES.get(field_name, [field_name])
        df_columns_lower = {col.lower().strip(): col for col in df.columns}
        
        for alias in aliases:
            if alias.lower() in df_columns_lower:
                return df_columns_lower[alias.lower()]
        
        return None
    
    def extract_mda_records(self, sheet_name: str = 0, 
                           skip_rows: int = 0,
                           max_rows: Optional[int] = None) -> List[MDARecord]:
        """
        Extract MDA records from sheet and validate.
        
        Args:
            sheet_name: Sheet to read (default: first sheet)
            skip_rows: Number of header rows to skip (default: 0)
            max_rows: Maximum number of rows to read (default: None = all)
            
        Returns:
            List of validated MDARecord objects
            
        Raises:
            ValueError: If required columns are missing
        """
        df, sheet_label = self.read_sheet(sheet_name)
        
        # Find required columns
        name_col = self._find_column(df, "name")
        acronym_col = self._find_column(df, "acronym")
        email_col = self._find_column(df, "email")
        website_col = self._find_column(df, "website_url")
        
        if not all([name_col, acronym_col, email_col]):
            missing = []
            if not name_col:
                missing.append("Name")
            if not acronym_col:
                missing.append("Acronym")
            if not email_col:
                missing.append("Email")
            
            raise ValueError(
                f"Missing required columns in sheet '{sheet_label}': {', '.join(missing)}\n"
                f"Available columns: {', '.join(df.columns)}\n"
                f"Expected column names (case-insensitive): {self.COLUMN_ALIASES}"
            )
        
        # Extract rows
        if skip_rows > 0:
            df = df.iloc[skip_rows:]
        if max_rows:
            df = df.head(max_rows)
        
        records = []
        errors = []
        
        for idx, row in df.iterrows():
            try:
                record = MDARecord(
                    name=row[name_col],
                    acronym=row[acronym_col],
                    email=row[email_col],
                    website_url=row.get(website_col) if website_col else None
                )
                records.append(record)
            except Exception as e:
                error_msg = f"Row {idx + skip_rows + 1}: {str(e)}"
                errors.append(error_msg)
                logger.warning(error_msg)
        
        logger.info(
            f"Extracted {len(records)} valid MDA records from sheet '{sheet_label}'"
            f"{f' ({len(errors)} errors)' if errors else ''}"
        )
        
        if errors:
            logger.warning(f"Validation errors:\n" + "\n".join(errors[:10]))
        
        return records