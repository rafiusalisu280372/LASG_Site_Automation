# LASG MDA Automation Framework

**Version:** 2.0.0  
**Phase:** 2 - SuperAdmin MDA Setup  
**Status:** Production Ready

Enterprise-grade Playwright automation framework for automating Lagos State Government (LASG) MDA (Ministry/Department/Agency) setup on the WebKit CMS platform.

## Overview

This framework automates the SuperAdmin workflow for creating 148+ MDAs by:
1. Reading MDA data from Excel (name, acronym, email)
2. Validating and normalizing the data
3. Automating browser-based form submission
4. Tracking progress with resumable checkpoints
5. Generating comprehensive HTML/JSON reports

### Key Features

✅ **Data-Driven** - No code changes needed for new MDAs  
✅ **Resumable** - Crash at MDA #87? Resume from #88 next run  
✅ **Error Resilient** - Intelligent retries with exponential backoff  
✅ **Auditable** - Full logging and reporting  
✅ **Maintainable** - Clean architecture with page objects and config-driven selectors  
✅ **Scalable** - Ready for parallel workers in Phase 5+  

---

## Installation

### Prerequisites

- **Python 3.12+** (recommended 3.12 for best compatibility)
- **pip** package manager
- **Chrome/Chromium browser** (Playwright will install it automatically)
- **Excel file** with MDA data (name, acronym, email columns)

### Quick Setup

```bash
# Clone or navigate to project directory
cd mda_automation

# Create virtual environment (recommended)
python3.12 -m venv venv
source venv/bin/activate  # macOS/Linux
# OR
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

---

## Usage

### Running the Automation

```bash
# From project root, run the CLI
python -m mda_automation.cli run

# Or with options
python -m mda_automation.cli run \
  --file path/to/mdas.xlsx \
  --headless true \
  --url "https://admin.lasg.gov.ng"
```

### Interactive Workflow

When you run the CLI, it will:

1. **Select Excel File** - GUI file picker (or manual input)
2. **Validate Data** - Check all required fields and format
3. **Show Preview** - Display first 5 MDAs to verify correctness
4. **Confirm** - Ask before starting automation
5. **Execute** - Populate forms and track progress
6. **Report** - Generate HTML and JSON reports

### Example Session

```
✓ Selected: /Users/you/MDAs_List.xlsx
✓ Extracted 148 records
✓ Normalized: 148 input → 0 duplicates → 0 invalid → 148 valid

MDA Preview (First 5):
  1. Lagos State Health Service Management Agency | LASSHA | lassha@lasg.gov.ng
  2. Lagos Education Intelligence Platform | LEIP | leip@lasg.gov.ng
  ...

Start automation? [Y/n]: y

[████████████████----] 144/148 | Completed: 144 | Failed: 0 | Elapsed: 12m 34s

✓ Automation completed!
  Success Rate: 97.3%
  Reports: ./reports/mda_setup_20250821_143022.html
```

### Dry Run (Validation Only)

Test without running automation:

```bash
python -m mda_automation.cli run \
  --file path/to/mdas.xlsx \
  --dry-run
```

### Check Previous Run Status

```bash
python -m mda_automation.cli status 20250821_143022
```

---

## Excel File Format

Your Excel file should have columns:

| Name | Acronym | Email |
|------|---------|-------|
| Lagos State Health Service Management Agency | LASSHA | lassha@lasg.gov.ng |
| Lagos Education Intelligence Platform | LEIP | leip@lasg.gov.ng |
| ... | ... | ... |

**Column Name Flexibility:**
The framework is flexible with column names:
- **Name**: "name", "mda_name", "agency_name", "organization"
- **Acronym**: "acronym", "code", "short_name"
- **Email**: "email", "email_address", "contact_email"

---

## Project Structure

```
mda_automation/
├── __init__.py
├── cli.py                              # Entry point
├── config.yaml                         # Configuration (selectors, timeouts, etc.)
├── requirements.txt                    # Python dependencies
│
├── core/                               # Core models and state management
│   ├── models.py                       # Pydantic models (MDARecord, Checkpoint)
│   ├── checkpoint.py                   # SQLite-based progress tracking
│   └── logger.py                       # Structured logging
│
├── ingestion/                          # Data pipeline
│   ├── excel_reader.py                 # Excel file parsing
│   └── normalizer.py                   # Data validation and deduplication
│
├── browser/                            # Browser automation
│   ├── browser_manager.py              # Playwright setup
│   └── page_objects/
│       └── superadmin_mda.py           # Form interaction abstraction
│
├── workflows/                          # Orchestration
│   └── superadmin_setup.py             # Main automation loop
│
├── utils/                              # Utilities
│   ├── validators.py                   # Email, acronym validation
│   └── retry.py                        # Intelligent retry logic
│
├── reporters/                          # Report generation
│   └── report.py                       # HTML and JSON reports
│
├── tests/                              # Unit tests
│   ├── conftest.py                     # Pytest fixtures
│   ├── test_ingestion.py               # Data pipeline tests
│   ├── test_models.py                  # Model validation tests
│   └── test_workflow.py                # Workflow tests
│
├── data/                               # State and checkpoints
│   └── checkpoints.db                  # SQLite checkpoint database
│
└── logs/                               # Execution logs
    ├── mda_automation.log              # Full detailed log
    └── mda_automation_errors.log       # Errors only
```

---

## Configuration

Edit `config.yaml` to customize:

### Form Selectors

When the SuperAdmin form structure changes, update the CSS selectors:

```yaml
form_selectors:
  mda_name_input: "#mda-name-input"        # CSS selector for name field
  mda_acronym_input: "#mda-acronym-input"  # CSS selector for acronym field
  submit_button: "button[type='submit']"   # CSS selector for submit button
```

### Retry Behavior

```yaml
retry:
  max_attempts: 3                    # How many times to retry failed MDAs
  network_retry_base_seconds: 2      # Starting wait time
  network_retry_max_seconds: 60      # Maximum wait between retries
```

### Timeouts

```yaml
automation:
  navigation_timeout: 30000          # Page load timeout (ms)
  verification_timeout: 10000        # Success message detection timeout (ms)
  inter_mda_delay: 1                # Pause between submissions (s)
```

---

## Reports

After each run, two reports are generated:

### HTML Report (`./reports/mda_setup_YYYYMMDD_HHMMSS.html`)

- Summary statistics
- Success rate with visual progress bar
- Detailed failure list
- Timestamps and execution duration

**Open in any web browser**

### JSON Report (`./reports/mda_setup_YYYYMMDD_HHMMSS.json`)

- Machine-readable statistics
- Complete failure details for re-processing
- Session metadata
- Integration-friendly for CI/CD

---

## Checkpointing & Resume

The framework uses SQLite for **resumable runs**:

1. **First Run:** Reads Excel, creates checkpoint records (status=pending)
2. **During Run:** Updates checkpoint status as each MDA completes
3. **On Crash:** Next run loads pending MDAs and resumes from where it stopped
4. **Report:** Failed MDAs saved for retry phase

**Checkpoint Database:** `./data/checkpoints.db`

Clear checkpoints for a fresh start:

```python
from mda_automation.core import CheckpointDB

db = CheckpointDB()
db.clear_session("session_id")  # Clears all records for that session
```

---

## Logging

All events logged to `./logs/`:

- **mda_automation.log** - Detailed debug logs (500MB rotation, 7-day retention)
- **mda_automation_errors.log** - Errors only

Adjust logging level in `config.yaml`:

```yaml
logging:
  level: "DEBUG"  # INFO, DEBUG, WARNING, ERROR
```

---

## Testing

Run unit tests:

```bash
pytest tests/ -v
pytest tests/test_ingestion.py -v    # Test Excel parsing
pytest tests/test_models.py -v       # Test data validation
pytest tests/test_workflow.py -v     # Test automation logic
```

---

## Troubleshooting

### "File not found" Error

Ensure Excel file path is correct:

```bash
# Absolute path recommended
python -m mda_automation.cli run --file "/Users/you/Desktop/mdas.xlsx"
```

### Form Selectors Not Found

The form structure may have changed. Update selectors in `config.yaml`:

```bash
# Check actual form HTML
# Browser DevTools → Inspect → Find input element ID/class
# Update config.yaml with new selector
```

### Headless Mode Issues

If headless mode causes problems, run with GUI:

```bash
python -m mda_automation.cli run --headless false
```

Browser window will be visible - useful for debugging.

### Network Timeouts

Increase timeout in `config.yaml`:

```yaml
automation:
  navigation_timeout: 60000  # 60 seconds instead of 30
```

---

## Phases Overview

This is **Phase 2** of a 7-phase project:

1. **Phase 1** ✓ - Architecture & folder structure (completed)
2. **Phase 2** ✓ - SuperAdmin MDA Setup Automation (THIS - production ready)
3. **Phase 3** - Config System (centralized YAML management)
4. **Phase 4** - Selector Engine (dynamic XPath/CSS management)
5. **Phase 5** - Parallel Workers (concurrent MDA processing)
6. **Phase 6** - Advanced Reporting (dashboards, analytics)
7. **Phase 7** - Testing, Docker, CI-CD (containerization and deployment)

---

## Best Practices

### Data Quality

1. **Deduplicate first** - Remove duplicate emails before running
2. **Validate emails** - Use Gmail-style validation (name+tag@domain.com)
3. **Acronyms uppercase** - Framework normalizes automatically
4. **Consistent naming** - Use title case for MDA names

### Automation

1. **Start small** - Test with 5 MDAs first (`--max 5`)
2. **Dry run always** - Validate with `--dry-run` before full run
3. **Monitor first run** - Run with `--headless false` to watch
4. **Check logs** - Review `logs/mda_automation.log` for issues

### Maintenance

1. **Update selectors** - When SuperAdmin form changes
2. **Backup reports** - Save HTML reports to shared drive
3. **Version config** - Keep old `config.yaml` copies for reference

---

## Support & Debugging

### Get Help

1. Check `./logs/mda_automation.log` for detailed error messages
2. Review HTML report for failure patterns
3. Run `--dry-run` to isolate data issues from automation issues

### Enable Debug Logging

```yaml
logging:
  level: "DEBUG"
```

Then check `logs/mda_automation.log` for verbose output.

---

## License

MIT License - LASG Digital Infrastructure Project

---

## Version History

- **2.0.0** (2025-08-21) - Phase 2: SuperAdmin MDA automation - initial release
- **1.0.0** (2025-07-01) - Phase 1: Architecture & foundation

---

## Contact

**Rafiu** - Programme Analyst I, Lagos State Government  
Project: LASG Cloud Migration & MDA Automation

---

**Last Updated:** 2025-08-21