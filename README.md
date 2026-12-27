# Airtable Utilities Library

<div align="right">

![AI](https://img.shields.io/badge/AI-Templates-blueviolet)
![License](https://img.shields.io/badge/License-MIT-green)

</div>

A comprehensive Python library for Airtable automation, data quality management, and base analysis. This library provides a set of reusable tools for common Airtable operations, data synchronization, and reporting.

## Features

- **Data Synchronization**: CSV upload with smart field mapping
- **Data Quality**: Deduplication, bidirectional link maintenance, text-to-linked conversion
- **Reporting**: Table statistics, schema inspection, link analysis, action plan generation
- **Documentation**: Automation documentation with markdown generation, migration plans
- **Analysis**: Base schema analysis, link field duplicate detection, table usage statistics

## Installation

```bash
# Install in development mode
pip install -e .

# Install with PDF support (includes weasyprint and markdown)
pip install -e ".[pdf]"

# Install with development tools
pip install -e ".[dev]"
```

## Quick Start

```python
from airtable_utils import Config, AirtableClient

# Initialize with environment variables
config = Config()
client = AirtableClient(config.airtable_api_key, config.airtable_base_id)

# Get all records from a table
records = client.get_all_records("Projects")

# Create a record
client.create_record("Projects", {"Name": "New Project", "Status": "Active"})

# Update a record
client.update_record("Projects", "rec123", {"Status": "Completed"})
```

## Configuration

Create a `.env` file with your credentials:

```env
# Airtable (required)
AIRTABLE_API_KEY=your_api_key
AIRTABLE_BASE_ID=your_base_id
```

## Quick Workflow: Analyze & Report

The fastest way to analyze your Airtable base and generate reports:

```bash
# 1. Install with PDF support
make install-pdf

# 2. Create .env file
make env
# Edit .env with your API key and base ID

# 3. Run complete analysis and reporting workflow
make full-report
```

This generates:
- Schema analysis (fields, links, relationships)
- Link field analysis (duplicates, unused fields)
- Usage statistics (table sizes, field counts)
- Prioritized ACTION_PLAN.md with cleanup recommendations
- PDF versions of all reports

**Next steps:**
```bash
# Document specific tables in detail
make document-tables TABLES="Contacts Companies Projects"

# Generate migration plan for table consolidation
make migration-plan SOURCE="Old Table" TARGET="New Table"
```

## Modules

### Core (`airtable_utils.core`)

Shared utilities used across all modules.

```python
from airtable_utils import Config, AirtableClient

# Configuration management
config = Config.for_airtable_only()

# Airtable client
client = AirtableClient(config.airtable_api_key, config.airtable_base_id)
records = client.get_all_records("Contacts", formula="{Status}='Active'")
```

### Data Sync (`airtable_utils.sync`)

Tools for synchronizing data to/from Airtable.

#### CSV Uploader

```python
from airtable_utils import CSVUploader, FieldMapper, FieldType

# Create a field mapper
mapper = FieldMapper()
mapper.add_mapping("Email", "Email", FieldType.TEXT)
mapper.add_mapping("Tags", "Tags", FieldType.MULTI_SELECT)
mapper.add_mapping("Join Date", "Join Date", FieldType.DATE)

# Upload CSV
uploader = CSVUploader("Contacts", mapper=mapper)
stats = uploader.upload("contacts.csv", unique_field="Email", dry_run=True)
```

### Data Quality (`airtable_utils.data_quality`)

Tools for maintaining data quality.

#### Deduplicator

```python
from airtable_utils import Deduplicator

dedup = Deduplicator("Contacts", unique_field="Email")
dedup.add_linked_table("Companies", "Contact")
dedup.add_linked_table("Projects", "Contact")

# Always dry run first!
stats = dedup.run(dry_run=True)

# Then apply changes
stats = dedup.run(dry_run=False)
```

#### Bidirectional Linker

Ensures self-linking fields maintain bidirectional relationships.

```python
from airtable_utils import BidirectionalLinker

linker = BidirectionalLinker("Contacts", "Related Contacts")
linker.run(dry_run=True)
```

#### Text to Linked Converter

Converts text references to linked records.

```python
from airtable_utils import TextToLinkedConverter

converter = TextToLinkedConverter(
    source_table="Projects",
    linked_table="Contacts",
    text_field="Team Members",
    linked_field="Team",
    linked_primary_field="Name"
)
converter.run(dry_run=True)
```

#### Field Processor

Processes and transforms field values.

```python
from airtable_utils import FieldProcessor

processor = FieldProcessor("Projects")
processor.add_text_to_multiselect("Tags", "Tags (Auto)")
processor.run(dry_run=True)
```

### Reporting (`airtable_utils.reporting`)

Tools for generating reports.

#### Table Statistics

```python
from airtable_utils import TableStats

stats = TableStats()
report = stats.generate_report()
stats.print_report()
stats.save_csv("usage_report.csv")
```

#### Schema Inspector

Inspect and document your Airtable base schema, including all fields and linked relationships.

```python
from airtable_utils import SchemaInspector

inspector = SchemaInspector()
inspector.generate_report()

# Save reports (creates _fields.csv and _links.csv)
inspector.save_csv("reports/schema_report")

# Print visual link map
inspector.print_link_map()

# Get statistics
stats = inspector.get_link_statistics()
print(f"Total link fields: {stats['total_link_fields']}")
print(f"Bidirectional links: {stats['bidirectional_links']}")

# Find tables without links
tables_no_links = inspector.find_tables_without_links()
```

**Generated Reports:**
- `schema_report_fields.csv`: All fields by table with types
- `schema_report_links.csv`: All linked record relationships

#### Link Analyzer

Analyze linked record field usage to identify duplicates and unused links.

```python
from airtable_utils import LinkAnalyzer

analyzer = LinkAnalyzer()
analyzer.analyze()

# Save reports (creates _usage.csv, _duplicates.csv, _unused.csv)
analyzer.save_report("reports/link_analysis")

# Print issues to console
analyzer.print_issues()

# Get summary
summary = analyzer.get_summary()
print(f"Usage rate: {summary['usage_rate']}%")
print(f"Duplicate link sets: {summary['duplicate_link_sets']}")
print(f"Unused link fields: {summary['unused_link_fields']}")
```

**What it finds:**
- **Duplicate links**: Multiple fields linking to the same table
- **Unused links**: Link fields with no actual data
- **Usage statistics**: How many records use each link field

#### Automation Documenter

Document your Airtable automations with markdown reports.

```python
from airtable_utils import AutomationDocumenter

documenter = AutomationDocumenter()

# Create a template configuration file
documenter.create_automation_template("automations.yaml")

# Load and document automations
documenter.load_automations("automations.yaml")
documenter.validate_references()  # Validate table/field references
documenter.generate_markdown("docs/automations.md")

# Scan base for formula/rollup fields (potential automations)
inferred = documenter.scan_base_for_automations()
```

**Automation Configuration Format (YAML):**
```yaml
automations:
  - name: "Sync Projects to Tasks"
    purpose: "Automatically create tasks when a project is created"
    status: "active"
    trigger:
      type: "record_created"
      table: "Projects"
    actions:
      - type: "create_record"
        table: "Tasks"
        fields: ["Name", "Project", "Status"]
    tables_used: ["Projects", "Tasks"]
    interfaces_used: ["Project Dashboard"]
```

## CLI Commands

The package provides convenient CLI commands for all operations. Each command has both a short form (recommended) and a long form.

### Analysis Commands

```bash
# Generate schema analysis (fields and links)
airtable-schema --output reports/schema --print-links

# Analyze link field usage (find duplicates and unused links)
airtable-links --output reports/link_analysis --print-issues

# Generate table usage statistics
airtable-stats --output reports/usage.csv
```

### Reporting Commands

```bash
# Generate detailed table documentation
airtable-document-tables --tables "Contacts" "Companies" "Projects"
# Or document all tables:
airtable-document-tables

# Generate prioritized action plan from CSV analysis
airtable-action-plan --pdf

# Generate migration plan for table consolidation
airtable-migration-plan \
    --source "Source Table" \
    --target "Target Table" \
    --pdf

# Convert markdown reports to PDF
airtable-md-to-pdf reports/ACTION_PLAN.md
airtable-md-to-pdf reports/*.md
```

### Data Quality Commands

```bash
# Deduplicate records
airtable-dedup \
    --table Contacts \
    --field Email \
    --linked-table "Companies:Contact" \
    --dry-run

# Document automations
airtable-docs
```

### Complete Workflow Example

Run a full base analysis and generate all reports:

```bash
# Step 1: Run all analysis commands
make schema      # Or: airtable-schema --output reports/schema --print-links
make links       # Or: airtable-links --output reports/link_analysis --print-issues
make stats       # Or: airtable-stats --output reports/usage.csv

# Step 2: Generate action plan
make action-plan # Or: airtable-action-plan --pdf

# Step 3: Document specific tables
make document-tables TABLES="Contacts Companies Projects"

# Step 4: Generate migration plan (if consolidating tables)
make migration-plan SOURCE="Old Table" TARGET="New Table"

# Or run everything at once:
make full-report
```

### Using Long Form (Module Syntax)

If you prefer the explicit module syntax:

```bash
# Analysis
python -m airtable_utils.scripts.run_schema_inspector \
    --output reports/schema --print-links

python -m airtable_utils.scripts.run_link_analyzer \
    --output reports/link_analysis --print-issues

python -m airtable_utils.scripts.run_table_stats \
    --output reports/usage.csv

# Reporting
python -m airtable_utils.scripts.run_table_documenter \
    --tables "Contacts" "Companies"

python -m airtable_utils.scripts.run_action_plan_generator --pdf

python -m airtable_utils.scripts.run_migration_plan_generator \
    --source "Source Table" \
    --target "Target Table" \
    --pdf

python -m airtable_utils.scripts.run_markdown_to_pdf reports/ACTION_PLAN.md

# Data Quality
python -m airtable_utils.scripts.run_deduplication \
    --table Contacts --field Email \
    --linked-table "Companies:Contact" \
    --dry-run
```

### Makefile Shortcuts

For convenience, use the Makefile commands:

```bash
make help              # Show all available commands
make install-pdf       # Install with PDF support
make full-report       # Run complete reporting workflow
make document-tables   # Generate table documentation
make action-plan       # Generate action plan with PDF
make reports-to-pdf    # Convert all markdown reports to PDF
```

## Project Structure

```
airtable_utils/
├── __init__.py              # Package exports
├── README.md                # This file
├── core/                    # Shared utilities
│   ├── __init__.py
│   ├── config.py            # Configuration management
│   ├── airtable_client.py   # Airtable API wrapper
│   └── utils.py             # Common utilities
├── sync/                    # Data synchronization
│   ├── __init__.py
│   ├── csv_uploader.py      # CSV to Airtable
│   └── field_mapper.py      # Field type mapping
├── data_quality/            # Data quality tools
│   ├── __init__.py
│   ├── deduplication.py     # Find/fix duplicates
│   ├── bidirectional_link.py # Maintain bidirectional links
│   ├── text_to_linked.py    # Text to linked records
│   └── field_processor.py   # Field transformations
├── reporting/               # Reporting tools
│   ├── __init__.py
│   ├── table_stats.py       # Usage statistics
│   ├── schema_inspector.py  # Schema analysis
│   ├── link_analyzer.py     # Link field analysis
│   ├── action_plan_generator.py  # Action plan creation
│   └── migration_plan_generator.py  # Migration planning
└── scripts/                 # CLI entry points
    ├── __init__.py
    ├── run_deduplication.py
    ├── run_table_stats.py
    ├── run_schema_inspector.py
    ├── run_link_analyzer.py
    └── run_action_plan_generator.py
```

## Best Practices

1. **Always use dry run first**: All utilities support `dry_run=True` to preview changes.

2. **Use environment variables**: Never hardcode API keys in your scripts.

3. **Handle errors gracefully**: All utilities include comprehensive error handling and logging.

4. **Batch operations**: The library handles API rate limiting internally.

## Dependencies

- `pyairtable>=2.1.0` - Airtable API client
- `python-dotenv>=1.2.2` - Environment variable management
- `requests>=2.33.0` - HTTP requests
- `pyyaml>=6.0` - YAML parsing (for automation config)
- `weasyprint>=70.0` - PDF generation (optional)
- `markdown>=3.8.1` - Markdown to HTML conversion (optional)

## License

MIT License
