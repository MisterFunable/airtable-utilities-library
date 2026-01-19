# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a Python library (`airtable_utils`) for Airtable automation, data quality management, and base analysis. The library is distributed as an installable package with CLI commands for schema analysis, data quality operations, and generating actionable insights.

## Essential Commands

### Setup
```bash
# Install in development mode
pip install -e .

# Install with PDF support
pip install -e ".[pdf]"

# Install with development dependencies
pip install -e ".[dev]"

# Create .env from template
cp .env.example .env
# Or: make env
```

### Development
```bash
# Run tests
pytest
# Or: make test

# Format code
black airtable_utils/
# Or: make format

# Lint code
flake8 airtable_utils/
# Or: make lint

# Clean build artifacts
make clean
```

### Analysis & Reporting Workflow

The primary workflow for analyzing an Airtable base:

```bash
# Step 1: Generate schema analysis (creates schema_fields.csv and schema_links.csv)
airtable-schema --output reports/schema --print-links

# Step 2: Analyze link field usage (finds duplicates and unused links)
airtable-links --output reports/link_analysis --print-issues

# Step 3: Generate table usage statistics
airtable-stats --output reports/usage.csv

# Step 4: Generate detailed table documentation
python -m airtable_utils.scripts.run_table_documenter --priority-only

# Step 5: Document automations
airtable-docs

# Step 6: Generate ACTION_PLAN.md from CSV analysis
airtable-action-plan --pdf

# Step 7 (optional): Generate migration plan for table consolidation
airtable-migration-plan --source "Table A" --target "Table B" --pdf

# Or run complete base analysis (runs steps 1-5)
python airtable_utils/examples/analyze_base.py
# Or: make analyze
```

### Generating Action and Migration Plans from CSV Analysis

After running the analysis commands above, use the automated generators to create actionable plans:

**Generate Action Plan (from CSV analysis):**
```bash
# Generate ACTION_PLAN.md from CSV reports
airtable-action-plan

# With custom reports directory
airtable-action-plan --reports-dir custom_reports/

# Generate with PDF version
airtable-action-plan --pdf
```

The ACTION_PLAN.md includes:
- Priority matrix of cleanup tasks (P0, P1, P2)
- Duplicate link field consolidation plans
- Unused field removal recommendations
- Table normalization strategies
- Computed field optimization
- Current and target metrics

**Generate Migration Plan (for table consolidation):**
```bash
# Generate MIGRATION_PLAN.md for specific tables
airtable-migration-plan \
    --source "Source Table" \
    --target "Target Table" \
    --pdf

# With custom output path
airtable-migration-plan \
    --source "Contacts Old" \
    --target "Contacts New" \
    --output reports/CUSTOM_MIGRATION_PLAN.md
```

The MIGRATION_PLAN.md includes:
- Executive summary with record counts
- Field mapping (common and missing fields)
- Data migration strategy and script
- Automation migration procedures
- Pre-migration and post-migration checklists
- Cutover timeline and procedures
- Rollback plan
- Validation steps

**Convert Any Markdown to PDF:**
```bash
# Convert a single file
airtable-md-to-pdf reports/ACTION_PLAN.md

# Convert multiple files
airtable-md-to-pdf reports/*.md

# With custom output path
airtable-md-to-pdf reports/ACTION_PLAN.md --output custom/path.pdf
```

**Key Files Generated:**
- `reports/ACTION_PLAN.md`: Prioritized cleanup and optimization tasks
- `reports/*_MIGRATION_PLAN.md`: Detailed migration plans for table consolidation
- `reports/tables/*.md`: Individual table documentation
- `*.pdf`: PDF versions of any markdown file

### CLI Scripts
All CLI commands are defined in `setup.py` entry_points and can be run as:
```bash
# Via installed command
airtable-dedup --table Contacts --field Email --dry-run

# Or via module syntax
python -m airtable_utils.scripts.run_deduplication --table Contacts --field Email --dry-run
```

## Architecture

### Module Organization

The codebase follows a layered architecture with clear separation of concerns:

```
airtable_utils/
├── core/              # Foundation layer - shared across all modules
├── data_quality/      # Data quality operations layer
├── reporting/         # Analysis and reporting layer
├── sync/              # Data synchronization layer
├── scripts/           # CLI entry points
└── examples/          # Example usage scripts
```

### Core Layer (`core/`)

All other modules depend on the core layer. Key components:

- **Config** (`config.py`): Environment variable management with validation. Use `Config.for_airtable_only()` to validate required Airtable variables are present.

- **AirtableClient** (`airtable_client.py`): Wrapper around `pyairtable.Api` providing simplified interface. Key methods:
  - `get_table(name)` - Returns pyairtable Table object
  - `get_all_records(table, formula)` - Fetches all records with optional filtering
  - `get_table_schema(table)` - Returns field metadata including types and options
  - `list_tables()` - Returns all table names in the base
  - Caches table objects internally for efficiency

- **utils.py**: Common utilities used across all modules (logging setup, date formatting, text parsing).

### Reporting Layer (`reporting/`)

The reporting layer is the most important part of this codebase. It provides tools to analyze and document your Airtable base:

- **SchemaInspector** (`schema_inspector.py`):
  - Maps all tables, fields, and link relationships
  - Generates `schema_fields.csv` and `schema_links.csv`
  - Prints visual link maps
  - Identifies tables without links
  - Provides link statistics

- **LinkAnalyzer** (`link_analyzer.py`):
  - Finds duplicate link fields (multiple fields linking to same table)
  - Identifies unused link fields (no actual data)
  - Calculates usage statistics per link field
  - Generates `link_analysis_usage.csv`, `link_analysis_duplicates.csv`, `link_analysis_unused.csv`

- **TableStats** (`table_stats.py`):
  - Generates usage statistics for all tables
  - Record counts, field counts, computed field counts
  - Creates `usage.csv`

- **TableDocumenter** (`table_documenter.py`):
  - Generates comprehensive markdown documentation for each table
  - Includes field details with type-specific settings
  - Documents view configurations
  - Shows link relationships with Mermaid diagrams
  - Backs up view configurations to JSON

- **AutomationDocumenter** (`automation_documenter.py`):
  - Documents Airtable automations from YAML configuration
  - Validates table and field references
  - Generates markdown reports

- **ActionPlanGenerator** (`action_plan_generator.py`):
  - Analyzes CSV reports to generate prioritized ACTION_PLAN.md
  - Identifies duplicate link fields, unused fields, large tables
  - Creates P0/P1/P2 priority matrix with effort estimates
  - Includes current and target metrics

- **MigrationPlanGenerator** (`migration_plan_generator.py`):
  - Generates comprehensive MIGRATION_PLAN.md for table consolidation
  - Analyzes source and target tables to find missing fields
  - Creates field mapping and data migration scripts
  - Includes cutover procedures, rollback plans, and validation steps

- **MarkdownToPDFConverter** (`markdown_to_pdf.py`):
  - Converts markdown files to PDF format
  - Supports headers, code blocks, tables, lists
  - Use for converting ACTION_PLAN.md and MIGRATION_PLAN.md to PDFs

### Data Quality Layer (`data_quality/`)

Tools for maintaining and improving data quality:

- **Deduplicator** (`deduplication.py`): Finds and consolidates duplicate records, updating linked records
- **BidirectionalLinker** (`bidirectional_link.py`): Ensures self-linking fields maintain bidirectional relationships
- **TextToLinkedConverter** (`text_to_linked.py`): Converts text references to proper linked records
- **FieldProcessor** (`field_processor.py`): Transforms field values (e.g., text to multi-select)

### Module Dependencies

- **core**: No internal dependencies (uses only external libraries)
- **data_quality**: Depends on core (Config, AirtableClient)
- **reporting**: Depends on core (Config, AirtableClient)
- **sync**: Depends on core (Config, AirtableClient)
- **scripts**: Thin CLI wrappers that import from other modules

### Key Design Patterns

#### 1. Dry Run Pattern
All operations that modify data support `dry_run=True` parameter to preview changes without applying them. This is mandatory for testing and user safety.

```python
# All these classes support dry_run
dedup.run(dry_run=True)
linker.run(dry_run=True)
uploader.upload(csv_file, dry_run=True)
```

#### 2. Configuration Validation
Config class validates required environment variables at initialization:

```python
Config.for_airtable_only()  # Validates AIRTABLE_API_KEY and AIRTABLE_BASE_ID
```

#### 3. Fluent Builder Pattern
Some classes support method chaining for configuration:

```python
dedup = Deduplicator("Contacts", "Email")
dedup.add_linked_table("Companies", "Contact")
     .add_linked_table("Projects", "Contact")
     .run(dry_run=True)
```

#### 4. Statistics Return Pattern
Operations return statistics dictionaries summarizing what was done:

```python
stats = dedup.run()
# Returns: {"duplicates_found": 5, "records_updated": 12, "records_deleted": 5}
```

## Environment Configuration

The `.env` file is required for all operations. Required variables:

```env
AIRTABLE_API_KEY=pat_xxxxx    # Required - get from https://airtable.com/create/tokens
AIRTABLE_BASE_ID=appXXXXX     # Required - find in URL
```

## Working with Linked Records

Linked records are a central concept in Airtable and this codebase:

- **Link fields** store arrays of record IDs: `["recXXX", "recYYY"]`
- **Bidirectional links** require maintaining both sides of the relationship
- **Schema analysis** tools help identify link patterns and issues
- **Duplicate links** occur when multiple fields link to the same table (common issue)

Key link-related tools:
- `SchemaInspector`: Maps all link relationships in the base
- `LinkAnalyzer`: Finds duplicate link fields (multiple fields linking to same table) and unused links
- `BidirectionalLinker`: Ensures self-linking fields maintain both directions

## Analysis-to-Action Workflow

The typical workflow for improving an Airtable base:

1. **Run Analysis Commands**
   ```bash
   make analyze
   # Or run commands individually
   ```

2. **Review Generated CSV Reports**
   - `reports/schema_fields.csv`: All fields by table
   - `reports/schema_links.csv`: All link relationships
   - `reports/link_analysis_duplicates.csv`: Duplicate link fields to consolidate
   - `reports/link_analysis_unused.csv`: Unused fields to delete
   - `reports/usage.csv`: Table sizes and statistics

3. **Create Action Plan**
   - Analyze the CSVs to identify issues
   - Create `reports/ACTION_PLAN.md` with prioritized tasks
   - Include: duplicate consolidation, unused field cleanup, normalization recommendations

4. **Create Migration Plans (if needed)**
   - For table consolidations, create `reports/[TABLE]_MIGRATION_PLAN.md`
   - Include: field mapping, data migration script, automation updates, rollback procedures

5. **Execute Changes**
   - Use data quality tools (Deduplicator, etc.) with `dry_run=True` first
   - Run actual changes after validation
   - Re-run analysis to verify improvements

## Package Distribution

The package uses setuptools with:
- **Version**: Defined in `setup.py` (currently 1.0.0)
- **Entry points**: CLI commands installed as executables
- **Extras**: `[pdf]` for PDF support, `[dev]` for development tools
- **Python requirement**: >=3.8

## Testing Notes

- Tests use pytest framework
- No test files currently exist in repository (opportunity for contribution)
- All modules have comprehensive error handling and logging
- Use `dry_run=True` extensively for manual testing before applying changes

## Code Style

- Python 3.8+ with type hints
- Black formatter for consistency
- Flake8 for linting
- Docstrings follow NumPy style
- All classes and public methods are documented
