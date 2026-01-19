"""
Airtable Utilities Library

A comprehensive Python library for Airtable automation, data quality management, and base analysis.

Modules:
    core: Shared utilities (config, clients, helpers)
    sync: Data synchronization (CSV upload, field mapping)
    data_quality: Data quality tools (deduplication, linking)
    reporting: Reporting tools (stats, schema analysis, action plans)
    scripts: CLI entry points

Quick Start:
    from airtable_utils import Config, AirtableClient

    config = Config()
    client = AirtableClient(config.airtable_api_key, config.airtable_base_id)
    records = client.get_all_records("Projects")
"""

__version__ = "2.0.0"

# Core utilities
from .core import (
    Config,
    get_env_var,
    AirtableClient,
    setup_logging,
    format_date,
    parse_multi_value,
    sanitize_text,
)

# Data sync
from .sync import (
    CSVUploader,
    FieldMapper,
    FieldType,
)

# Data quality
from .data_quality import (
    Deduplicator,
    BidirectionalLinker,
    TextToLinkedConverter,
    FieldProcessor,
)

# Reporting
from .reporting import (
    TableStats,
    PDFReportGenerator,
    SchemaInspector,
    LinkAnalyzer,
    AutomationDocumenter,
    TableDocumenter,
    ActionPlanGenerator,
    MigrationPlanGenerator,
)

# Optional PDF support - only import if weasyprint is available
try:
    from .reporting import MarkdownToPDFConverter, convert_markdown_to_pdf
    _PDF_AVAILABLE = True
except ImportError:
    MarkdownToPDFConverter = None
    convert_markdown_to_pdf = None
    _PDF_AVAILABLE = False

__all__ = [
    # Version
    "__version__",
    # Core
    "Config",
    "get_env_var",
    "AirtableClient",
    "setup_logging",
    "format_date",
    "parse_multi_value",
    "sanitize_text",
    # Sync
    "CSVUploader",
    "FieldMapper",
    "FieldType",
    # Data Quality
    "Deduplicator",
    "BidirectionalLinker",
    "TextToLinkedConverter",
    "FieldProcessor",
    # Reporting
    "TableStats",
    "PDFReportGenerator",
    "SchemaInspector",
    "LinkAnalyzer",
    "AutomationDocumenter",
    "TableDocumenter",
    "ActionPlanGenerator",
    "MigrationPlanGenerator",
    "MarkdownToPDFConverter",
    "convert_markdown_to_pdf",
]
