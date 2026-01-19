# Report Generation Utilities

This document describes the new report generation utilities added to `airtable_utils`.

## Overview

Three new utilities have been added to automate the generation of action plans and migration plans from CSV analysis:

1. **ActionPlanGenerator** - Generates prioritized cleanup action plans
2. **MigrationPlanGenerator** - Generates table consolidation migration plans
3. **MarkdownToPDFConverter** - Converts markdown reports to PDF format

## Installation

These utilities require the `weasyprint` and `markdown` packages for PDF generation:

```bash
# Install with PDF support
pip install -e ".[pdf]"

# Or install packages separately
pip install weasyprint markdown
```

## 1. Action Plan Generator

Analyzes CSV reports and generates a prioritized `ACTION_PLAN.md` with cleanup recommendations.

### What it analyzes

- **Duplicate link fields** (from `link_analysis_duplicates.csv`)
- **Unused link fields** (from `link_analysis_unused.csv`)
- **Large tables** (from `schema_fields.csv` and `usage.csv`)
- **Complex computed fields** (from `usage.csv`)

### Usage

**Command Line:**
```bash
# Generate from default reports/ directory
airtable-action-plan

# With custom reports directory
airtable-action-plan --reports-dir custom_reports/

# Generate with PDF version
airtable-action-plan --pdf --output reports/ACTION_PLAN.md
```

**Python API:**
```python
from airtable_utils import ActionPlanGenerator

# Initialize generator
generator = ActionPlanGenerator(reports_dir="reports")

# Analyze CSV reports
generator.analyze()

# Generate action plan
output_path = generator.generate_plan("reports/ACTION_PLAN.md")
print(f"Action plan saved to: {output_path}")
```

### What's in the ACTION_PLAN.md

The generated action plan includes:

- **Priority Matrix** - P0/P1/P2 prioritization with effort estimates
- **P0 Actions** - Critical cleanup tasks (unused fields, duplicates)
- **P1 Actions** - High-value optimizations (large table normalization)
- **P2 Actions** - Performance improvements (computed field optimization)
- **Current Metrics** - Base statistics before cleanup
- **Target Metrics** - Goals after cleanup
- **Next Steps** - Recommended execution order

### Prerequisites

Run these commands first to generate the required CSV files:

```bash
airtable-schema --output reports/schema
airtable-links --output reports/link_analysis
airtable-stats --output reports/usage.csv
```

Or run all at once:
```bash
make analyze
```

## 2. Migration Plan Generator

Generates comprehensive migration plans for consolidating tables.

### What it analyzes

- **Source table schema** - All fields and their types
- **Target table schema** - Existing fields
- **Record counts** - Number of records in each table
- **Missing fields** - Fields that need to be added to target
- **Common fields** - Fields that exist in both tables

### Usage

**Command Line:**
```bash
# Generate migration plan
airtable-migration-plan \
    --source "Source Table" \
    --target "Target Table"

# With custom output and PDF
airtable-migration-plan \
    --source "Contacts Old" \
    --target "Contacts New" \
    --output reports/CUSTOM_MIGRATION_PLAN.md \
    --pdf
```

**Python API:**
```python
from airtable_utils import MigrationPlanGenerator

# Initialize generator
generator = MigrationPlanGenerator(
    source_table="Source Table",
    target_table="Target Table"
)

# Analyze tables
generator.analyze()

# Generate migration plan
output_path = generator.generate_plan("reports/SOURCE_TABLE_MIGRATION_PLAN.md")
print(f"Migration plan saved to: {output_path}")
```

### What's in the MIGRATION_PLAN.md

The generated migration plan includes:

- **Executive Summary** - Overview with record counts and success factors
- **Phase 1: Field Migration** - List of missing fields to add
- **Phase 2: Data Migration** - Strategy and Python migration script
- **Phase 3: Automation Migration** - Steps to update automations
- **Phase 4: Cutover Plan** - Timeline and procedures
- **Phase 5: Rollback Plan** - How to revert if needed
- **Phase 6: Validation** - Post-migration checks and success criteria

### Example Migration Plan Structure

```markdown
# Table A → Table B
## Migration Plan & Cutover Strategy

**Date:** 2026-01-18
**Source Table:** Table A (15,781 records)
**Target Table:** Table B (16,063 records)

## Executive Summary
This migration consolidates Table A into Table B by:
- Adding 27 missing fields
- Migrating 15,781 records
- Updating automations

## Phase 1: Field Migration
### Missing Fields to Add (27 fields)
- Field 1 (type: singleLineText)
- Field 2 (type: multipleRecordLinks)
...

## Phase 2: Data Migration
### Migration Script
```python
from airtable_utils import Config, AirtableClient
...
```
```

## 3. Markdown to PDF Converter

Converts any markdown file to PDF format.

### Features

- Supports headers (H1-H6)
- Code blocks with monospace font
- Tables with borders
- Lists (bullet and numbered)
- Horizontal rules
- Bold and italic text (syntax removed in PDF)

### Usage

**Command Line:**
```bash
# Convert a single file
airtable-md-to-pdf reports/ACTION_PLAN.md

# Convert multiple files
airtable-md-to-pdf reports/*.md

# With custom output path
airtable-md-to-pdf reports/ACTION_PLAN.md --output custom/path.pdf
```

**Python API:**
```python
from airtable_utils import convert_markdown_to_pdf, MarkdownToPDFConverter

# Simple conversion
pdf_path = convert_markdown_to_pdf("reports/ACTION_PLAN.md")

# Or use the class directly
converter = MarkdownToPDFConverter()
pdf_path = converter.convert(
    markdown_path="reports/ACTION_PLAN.md",
    output_path="reports/ACTION_PLAN.pdf"
)
```

### Supported Markdown Elements

| Element | Supported | Notes |
|---------|-----------|-------|
| Headers (H1-H6) | ✅ | Font size varies by level |
| Code blocks | ✅ | Monospace font, gray background |
| Tables | ✅ | Bordered, header row highlighted |
| Lists | ✅ | Bullet points and numbered |
| Bold/Italic | ✅ | Full support with weasyprint |
| Links | ✅ | Clickable links in PDF |
| Images | ✅ | Image embedding supported |

## Complete Workflow Example

Here's a complete workflow from analysis to action plan:

```bash
# 1. Run base analysis
airtable-schema --output reports/schema --print-links
airtable-links --output reports/link_analysis --print-issues
airtable-stats --output reports/usage.csv

# 2. Generate action plan
airtable-action-plan --pdf

# 3. Review action plan
open reports/ACTION_PLAN.pdf

# 4. For table consolidation, generate migration plan
airtable-migration-plan \
    --source "Old Table" \
    --target "New Table" \
    --pdf

# 5. Review migration plan
open reports/Old_Table_MIGRATION_PLAN.pdf
```

Or use the example script:

```bash
python airtable_utils/examples/generate_reports.py
```

## CLI Commands Summary

All new commands installed with the package:

```bash
# Generate action plan
airtable-action-plan [--reports-dir DIR] [--output FILE] [--pdf]

# Generate migration plan
airtable-migration-plan --source TABLE --target TABLE [--output FILE] [--pdf]

# Convert markdown to PDF
airtable-md-to-pdf FILE [FILE ...] [--output FILE]
```

## Programmatic Usage

```python
from airtable_utils import (
    ActionPlanGenerator,
    MigrationPlanGenerator,
    convert_markdown_to_pdf
)

# Generate action plan
action_gen = ActionPlanGenerator("reports")
action_gen.analyze()
action_plan_path = action_gen.generate_plan("reports/ACTION_PLAN.md")

# Generate migration plan
migration_gen = MigrationPlanGenerator("Source Table", "Target Table")
migration_gen.analyze()
migration_plan_path = migration_gen.generate_plan("reports/MIGRATION_PLAN.md")

# Convert to PDF
action_pdf = convert_markdown_to_pdf(action_plan_path)
migration_pdf = convert_markdown_to_pdf(migration_plan_path)
```

## Customization

### Custom Action Plan

You can extend `ActionPlanGenerator` to customize the generated plan:

```python
from airtable_utils.reporting import ActionPlanGenerator

class CustomActionPlanGenerator(ActionPlanGenerator):
    def _generate_p0_actions(self):
        # Custom P0 actions
        lines = super()._generate_p0_actions()
        lines.extend([
            "### Custom Action",
            "My custom action here",
            ""
        ])
        return lines
```

### Custom Migration Plan

Similarly for `MigrationPlanGenerator`:

```python
from airtable_utils.reporting import MigrationPlanGenerator

class CustomMigrationPlanGenerator(MigrationPlanGenerator):
    def _generate_validation(self):
        # Custom validation steps
        lines = super()._generate_validation()
        lines.extend([
            "### Additional Validation",
            "Custom validation steps",
            ""
        ])
        return lines
```

## Troubleshooting

### "weasyprint is required"

Install the PDF packages:
```bash
pip install weasyprint markdown
# Or
pip install -e ".[pdf]"
```

**Note:** Weasyprint requires system dependencies (GTK, Pango). On macOS use: `brew install pango`. On Ubuntu use: `apt-get install libpango-1.0-0 libpangoft2-1.0-0`.

### "Reports directory not found"

Run analysis commands first:
```bash
make analyze
```

### "No markdown files found"

Check the file path:
```bash
ls reports/*.md
```

### "Table not found"

Verify table names in Airtable match exactly (case-sensitive).

## Next Steps

After generating reports:

1. **Review ACTION_PLAN.md**
   - Prioritize actions with stakeholders
   - Schedule P0 actions within 2 weeks
   - Plan P1/P2 actions for next quarter

2. **Review MIGRATION_PLAN.md**
   - Get stakeholder approval
   - Test in sandbox environment
   - Schedule maintenance window

3. **Execute Changes**
   - Backup base before any changes
   - Use `dry_run=True` for testing
   - Monitor after each major change

4. **Re-analyze**
   - Run analysis commands again
   - Generate new action plan
   - Track improvement metrics

## See Also

- [CLAUDE.md](CLAUDE.md) - Complete guide to the codebase
- [README.md](README.md) - Quick start guide
- [airtable_utils/README.md](airtable_utils/README.md) - Full API documentation
