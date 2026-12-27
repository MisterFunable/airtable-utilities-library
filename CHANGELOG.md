# Changelog

All notable changes to the airtable_utils project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Tests for the core, data quality, sync and reporting modules (`make test`). They use an in-memory Airtable, so they need no account.
- `AirtableClient.get_table_schema()`

### Security

- PDF reports no longer load files or web addresses named in the report. Text typed into Airtable could use this to put a local file into the PDF. Images must now be embedded as `data:` addresses
- Raised the minimum versions of requests, python-dotenv, markdown, weasyprint and fpdf2 past their known vulnerabilities

### Fixed

- `airtable-migration-plan` always failed, because it used client methods that did not exist
- `Deduplicator` deleted a duplicate even when a link to it could not be moved, which lost the link
- `TextToLinkedConverter` removed links that were already in the field
- `find_record_by_field()` and `upsert_record()` failed for values with an apostrophe
- `LinkAnalyzer` stopped when one of several duplicate link fields could not be read
- `--pdf` ended with an error when weasyprint is not installed
- The package now asks for Python 3.10, which the current pyairtable needs
- `CSVUploader.upload_rows()` now counts rows in a dry run

## [2.0.0] - 2026-01-19

### 🚨 BREAKING CHANGES

This is a major release that removes JIRA integration features and makes the library Airtable-only. If you were using JIRA features, you'll need to stay on version 1.x or migrate to Airtable-only workflows.

#### Removed Features

- **JIRA Integration Completely Removed**
  - Removed `EpicCreator` class for creating JIRA epics from Airtable
  - Removed `TicketTagger` class for tagging JIRA tickets
  - Removed `EpicFiller` class for syncing JIRA linked issues
  - Removed `JiraClient` from core module
  - Removed `Config.for_jira_integration()` method
  - Removed all JIRA-related configuration variables (JIRA_URL, JIRA_TOKEN, JIRA_PROJECT_KEY, JIRA_EPIC_NAME_FIELD)

- **CLI Commands Removed**
  - Removed `airtable-epic-creator` command

- **Priority Tables Removed**
  - Removed hardcoded `PRIORITY_TABLES` list from `run_table_documenter.py`
  - Removed `--priority-only` flag from table documenter CLI
  - Use `--tables "Table1" "Table2" "Table3"` to specify specific tables instead

#### Changed Features

- **PDF Generation Backend Changed**
  - Switched from `fpdf2` to `weasyprint` for PDF generation
  - **Migration**: Install new dependencies with `pip install weasyprint markdown` or `pip install -e ".[pdf]"`
  - **Note**: Weasyprint requires system dependencies:
    - macOS: `brew install pango`
    - Ubuntu: `apt-get install libpango-1.0-0 libpangoft2-1.0-0`
  - **Benefits**: Full markdown support, no table truncation, clickable links, bold/italic rendering

- **Configuration Simplified**
  - `Config()` now only requires Airtable credentials
  - `Config.for_airtable_only()` is now equivalent to `Config()`
  - Removed `require_jira` parameter from Config.__init__()

- **Table Documenter CLI**
  - Changed `--priority-only` flag to `--tables` parameter
  - **Migration**: Instead of `--priority-only`, use `--tables "Table A" "Table B" "Table C"`
  - If no `--tables` specified, documents all tables (previous default behavior)

### ✨ Added

- Added `markdown>=3.5` as core dependency for improved markdown processing
- Better PDF formatting with professional CSS styling
- Full support for bold, italic, links, images in generated PDFs

### 📝 Documentation

- Updated all documentation to remove JIRA references
- Made all examples use generic table names instead of base-specific names
- Updated README.md with Airtable-only focus
- Updated CLAUDE.md with simplified architecture
- Updated REPORT_GENERATORS.md with weasyprint instructions

### 🔧 Dependencies

#### Added
- `markdown>=3.5` - Core dependency for markdown processing
- `weasyprint>=60.0` - Optional dependency for PDF generation (replaces fpdf2)

#### Removed
- `fpdf2>=2.7.0` - Replaced by weasyprint

#### Unchanged
- `pyairtable>=2.1.0`
- `python-dotenv>=0.19.0`
- `requests>=2.28.0`
- `pyyaml>=6.0`

### 🔄 Migration Guide

#### If you were NOT using JIRA features:
1. Update your dependencies: `pip install -e ".[pdf]"` (if using PDF features)
2. Update your code:
   - Change `config = Config.for_airtable_only()` to `config = Config()` (optional, both work)
   - Update table documenter: `--priority-only` → `--tables "Table1" "Table2"`
3. Test PDF generation with the new weasyprint backend

#### If you WERE using JIRA features:
1. **Option 1 (Recommended)**: Stay on version 1.x
   ```bash
   pip install airtable-utils==1.0.0
   ```

2. **Option 2**: Migrate to Airtable-only workflows
   - You'll need to remove all JIRA integration code
   - Consider using Airtable's native JIRA integration or Zapier/Make.com
   - Update to 2.0.0: `pip install airtable-utils==2.0.0`

### 📦 File Changes

#### Deleted Files
- `airtable_utils/scripts/run_epic_creator.py`
- `airtable_utils/core/jira_client.py`

#### Modified Files
- `airtable_utils/__init__.py` - Removed JIRA exports
- `airtable_utils/core/__init__.py` - Removed JiraClient import
- `airtable_utils/core/config.py` - Removed JIRA configuration
- `airtable_utils/reporting/markdown_to_pdf.py` - Complete rewrite with weasyprint
- `airtable_utils/scripts/run_table_documenter.py` - Removed PRIORITY_TABLES
- `airtable_utils/reporting/migration_plan_generator.py` - Generic examples in docstring
- `setup.py` - Updated dependencies, version bumped to 2.0.0
- `.env.example` - Removed JIRA configuration variables
- `README.md` - Removed JIRA sections, generic examples
- `CLAUDE.md` - Removed JIRA references, generic examples
- `REPORT_GENERATORS.md` - Updated for weasyprint, generic examples

## [1.0.0] - 2025-01-XX

### Initial Release

- Airtable automation tools
- JIRA integration features
- Data quality management
- Schema analysis and reporting
- CSV synchronization
- PDF report generation with fpdf2

---

## Version Numbering

We follow [Semantic Versioning](https://semver.org/):
- **MAJOR** version for incompatible API changes
- **MINOR** version for backwards-compatible functionality additions
- **PATCH** version for backwards-compatible bug fixes
