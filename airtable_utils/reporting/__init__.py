"""
Reporting utilities for Airtable.

This module provides tools for generating reports from Airtable data:
- Table usage statistics (records, attachments, storage)
- PDF report generation
- Schema inspection and link mapping
- Link usage analysis
- Automation documentation
- Comprehensive table documentation
- Action plan generation from CSV analysis
- Migration plan generation for table consolidation
- Markdown to PDF conversion
"""

from .table_stats import TableStats
from .pdf_generator import PDFReportGenerator
from .schema_inspector import SchemaInspector
from .link_analyzer import LinkAnalyzer
from .automation_documenter import AutomationDocumenter
from .table_documenter import TableDocumenter
from .action_plan_generator import ActionPlanGenerator
from .migration_plan_generator import MigrationPlanGenerator

# Optional PDF conversion - only available if weasyprint is installed
try:
    from .markdown_to_pdf import MarkdownToPDFConverter, convert_markdown_to_pdf
    _PDF_CONVERSION_AVAILABLE = True
except ImportError:
    # Gracefully handle missing weasyprint
    MarkdownToPDFConverter = None
    convert_markdown_to_pdf = None
    _PDF_CONVERSION_AVAILABLE = False

__all__ = [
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
