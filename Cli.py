"""
Command-line interface for MDA automation.
Interactive file selection, validation, and workflow execution.
"""

import sys
from pathlib import Path
from datetime import datetime
from typing import Optional
import time

import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.panel import Panel

from .core import logger, CheckpointDB, MDARecord
from .ingestion import ExcelReader, DataNormalizer
from .workflows import SyncWorkflow
from .reporters import ReportGenerator

app = typer.Typer(help="LASG MDA Automation - Automate SuperAdmin MDA Setup")
console = Console()


def select_excel_file(start_path: str = ".") -> Path:
    """
    Interactive file picker for Excel files.
    Falls back to command-line input if GUI unavailable.
    
    Args:
        start_path: Starting directory for file picker
        
    Returns:
        Path to selected Excel file
    """
    # Try tkinter first (GUI)
    try:
        import tkinter as tk
        from tkinter import filedialog
        
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        
        file_path = filedialog.askopenfilename(
            title="Select Excel file with MDA data",
            initialdir=start_path,
            filetypes=[
                ("Excel files", "*.xlsx *.xls"),
                ("All files", "*.*"),
            ]
        )
        
        root.destroy()
        
        if file_path:
            return Path(file_path)
        else:
            console.print("[red]No file selected.[/red]")
            sys.exit(1)
    
    except Exception as e:
        # Fallback: command-line input
        console.print(f"[yellow]GUI file picker unavailable: {e}[/yellow]")
        console.print("[cyan]Enter path to Excel file manually:[/cyan]")
        
        while True:
            file_path = console.input("[bold]File path:[/bold] ").strip()
            path = Path(file_path)
            
            if path.exists() and path.suffix in ['.xlsx', '.xls']:
                return path
            else:
                console.print("[red]File not found or not an Excel file. Try again.[/red]")


@app.command()
def run(
    excel_file: Optional[str] = typer.Option(
        None,
        "--file",
        "-f",
        help="Path to Excel file (optional, will prompt if not provided)",
    ),
    headless: bool = typer.Option(
        True,
        "--headless",
        help="Run browser in headless mode",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Validate data without running automation",
    ),
    max_mdas: Optional[int] = typer.Option(
        None,
        "--max",
        help="Maximum number of MDAs to process (for testing)",
    ),
    base_url: str = typer.Option(
        "https://admin.lasg.gov.ng",
        "--url",
        help="Base URL for admin platform",
    ),
):
    """
    Run SuperAdmin MDA automation workflow.
    
    Interactive CLI with file picker, validation, and progress tracking.
    """
    console.clear()
    console.print(Panel(
        "[bold cyan]LASG MDA Automation - Phase 2: SuperAdmin Setup[/bold cyan]",
        style="bold blue"
    ))
    
    try:
        # Step 1: Select Excel file
        console.print("[bold]Step 1: Select Excel File[/bold]")
        
        if excel_file:
            file_path = Path(excel_file)
        else:
            file_path = select_excel_file()
        
        if not file_path.exists():
            console.print(f"[red]Error: File not found: {file_path}[/red]")
            sys.exit(1)
        
        console.print(f"[green]✓[/green] Selected: [cyan]{file_path}[/cyan]")
        
        # Step 2: Read and validate Excel
        console.print("\n[bold]Step 2: Reading and Validating Data[/bold]")
        
        try:
            reader = ExcelReader(str(file_path))
            sheets = reader.list_sheets()
            console.print(f"Available sheets: {', '.join(sheets)}")
            
            # Use first sheet
            mda_records = reader.extract_mda_records(sheet_name=0)
            console.print(f"[green]✓[/green] Extracted [cyan]{len(mda_records)}[/cyan] records")
        
        except Exception as e:
            console.print(f"[red]Error reading Excel file: {e}[/red]")
            sys.exit(1)
        
        # Step 3: Normalize data
        console.print("\n[bold]Step 3: Normalizing Data[/bold]")
        
        normalizer = DataNormalizer()
        normalized_records, stats = normalizer.normalize_batch(mda_records)
        
        console.print(
            f"[green]✓[/green] Normalized: "
            f"[cyan]{stats['input_count']}[/cyan] input → "
            f"[yellow]{stats['duplicates_removed']}[/yellow] duplicates removed → "
            f"[red]{stats['invalid_records']}[/red] invalid → "
            f"[green]{stats['output_count']}[/green] valid"
        )
        
        # Apply max_mdas limit if specified
        if max_mdas:
            normalized_records = normalized_records[:max_mdas]
            console.print(f"[yellow]Limited to [cyan]{max_mdas}[/cyan] MDAs for testing[/yellow]")
        
        # Step 4: Show data preview
        console.print("\n[bold]Step 4: Data Preview[/bold]")
        
        table = Table(title=f"First 5 of {len(normalized_records)} MDAs")
        table.add_column("Name", style="cyan")
        table.add_column("Acronym", style="magenta")
        table.add_column("Email", style="green")
        
        for record in normalized_records[:5]:
            table.add_row(record.name, record.acronym, record.email)
        
        console.print(table)
        
        # Step 5: Dry run or execute
        if dry_run:
            console.print("\n[bold yellow]DRY RUN MODE[/bold yellow]")
            console.print("[green]✓[/green] Data validation successful - no automation executed")
            console.print(f"[cyan]Ready to process {len(normalized_records)} MDAs[/cyan]")
            return
        
        # Confirm before running
        console.print("\n[bold]Step 5: Ready to Start Automation[/bold]")
        console.print(f"[cyan]MDAs to process: {len(normalized_records)}[/cyan]")
        console.print(f"[cyan]Headless mode: {headless}[/cyan]")
        console.print(f"[cyan]Base URL: {base_url}[/cyan]")
        
        if not typer.confirm("Start automation?"):
            console.print("[yellow]Automation cancelled.[/yellow]")
            sys.exit(0)
        
        # Step 6: Run workflow
        console.print("\n[bold]Step 6: Executing Automation[/bold]")
        
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        checkpoint_db = CheckpointDB(db_path="./data/checkpoints.db")
        
        # Initialize checkpoints
        checkpoint_db.create_session(
            session_id=session_id,
            excel_file=str(file_path),
            total_mdas=len(normalized_records),
            checkpoint_path="./data/checkpoints.db",
        )
        
        for record in normalized_records:
            checkpoint_db.add_checkpoint(session_id, record)
        
        # Run workflow
        start_time = time.time()
        
        try:
            workflow = SyncWorkflow(
                session_id=session_id,
                mda_records=normalized_records,
                checkpoint_db=checkpoint_db,
                headless=headless,
                base_url=base_url,
            )
            
            stats = workflow.run()
        
        except Exception as e:
            console.print(f"[red]Workflow error: {e}[/red]")
            logger.error(f"Workflow failed: {e}", exc_info=True)
            sys.exit(1)
        
        duration = time.time() - start_time
        
        # Step 7: Generate reports
        console.print("\n[bold]Step 7: Generating Reports[/bold]")
        
        reporter = ReportGenerator(output_dir="./reports")
        report_paths = reporter.generate_report(
            session_id=session_id,
            checkpoint_db=checkpoint_db,
            stats=stats,
            duration_seconds=duration,
        )
        
        console.print(f"[green]✓[/green] HTML report: [cyan]{report_paths['html']}[/cyan]")
        console.print(f"[green]✓[/green] JSON report: [cyan]{report_paths['json']}[/cyan]")
        
        # Final summary
        console.print("\n[bold]Automation Summary[/bold]")
        
        summary_table = Table()
        summary_table.add_column("Metric", style="cyan")
        summary_table.add_column("Value", style="green")
        
        summary_table.add_row("Completed", str(stats.get("completed", 0)))
        summary_table.add_row("Failed", str(stats.get("failed", 0)))
        summary_table.add_row("Pending", str(stats.get("pending", 0)))
        summary_table.add_row("Duration", f"{duration:.1f}s")
        
        success_rate = (
            stats.get("completed", 0) / len(normalized_records) * 100
            if normalized_records else 0
        )
        summary_table.add_row("Success Rate", f"{success_rate:.1f}%")
        
        console.print(summary_table)
        
        console.print("\n[bold green]✓ Automation completed![/bold green]")
    
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"\n[red]Unexpected error: {e}[/red]")
        logger.error(f"Unexpected error: {e}", exc_info=True)
        sys.exit(1)


@app.command()
def status(session_id: str = typer.Argument(..., help="Session ID to check")):
    """Check status of a previous automation run."""
    try:
        checkpoint_db = CheckpointDB(db_path="./data/checkpoints.db")
        stats = checkpoint_db.get_session_stats(session_id)
        failed = checkpoint_db.get_failed_mdas(session_id)
        
        console.print(Panel(f"[bold]Session: {session_id}[/bold]"))
        
        table = Table()
        table.add_column("Status", style="cyan")
        table.add_column("Count", style="green")
        
        table.add_row("Total", str(stats["total"]))
        table.add_row("Completed", str(stats["completed"]))
        table.add_row("Failed", str(stats["failed"]))
        table.add_row("Pending", str(stats["pending"]))
        
        console.print(table)
        
        if failed:
            console.print(f"\n[bold]Failed MDAs ({len(failed)}):[/bold]")
            for mda in failed[:10]:
                console.print(f"  • {mda['mda_name']} - {mda.get('error_type', 'unknown')}")
    
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


if __name__ == "__main__":
    app()