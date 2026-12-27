"""
Markdown to PDF Converter.

Converts markdown reports (ACTION_PLAN.md, MIGRATION_PLAN.md, etc.) to PDF format using weasyprint.
"""

from pathlib import Path
from typing import Optional

from ..core import setup_logging

logger = setup_logging(__name__)

# Lazy imports - only import when actually needed
# This allows the package to be imported even if weasyprint is not installed
WEASYPRINT_AVAILABLE = False
MARKDOWN_AVAILABLE = False
HTML = None
CSS = None
markdown = None


# CSS styling for PDF output
PDF_CSS = """
@page {
    size: letter;
    margin: 1in;
}

body {
    font-family: "Helvetica", "Arial", sans-serif;
    font-size: 10pt;
    line-height: 1.5;
    color: #333;
}

h1 {
    font-size: 18pt;
    font-weight: bold;
    color: #000;
    margin-top: 0.5in;
    margin-bottom: 0.25in;
    border-bottom: 2px solid #333;
    padding-bottom: 0.1in;
}

h2 {
    font-size: 14pt;
    font-weight: bold;
    color: #000;
    margin-top: 0.3in;
    margin-bottom: 0.15in;
    border-bottom: 1px solid #ccc;
    padding-bottom: 0.05in;
}

h3 {
    font-size: 12pt;
    font-weight: bold;
    color: #333;
    margin-top: 0.2in;
    margin-bottom: 0.1in;
}

h4, h5, h6 {
    font-size: 11pt;
    font-weight: bold;
    color: #555;
    margin-top: 0.15in;
    margin-bottom: 0.08in;
}

p {
    margin-bottom: 0.1in;
}

code {
    font-family: "Courier New", "Courier", monospace;
    font-size: 9pt;
    background-color: #f5f5f5;
    padding: 2px 4px;
    border-radius: 3px;
}

pre {
    background-color: #f5f5f5;
    border: 1px solid #ddd;
    border-radius: 3px;
    padding: 0.1in;
    margin: 0.1in 0;
    overflow-x: auto;
}

pre code {
    background-color: transparent;
    padding: 0;
}

table {
    border-collapse: collapse;
    width: 100%;
    margin: 0.1in 0;
    font-size: 9pt;
}

th {
    background-color: #f0f0f0;
    border: 1px solid #ddd;
    padding: 6px 8px;
    text-align: left;
    font-weight: bold;
}

td {
    border: 1px solid #ddd;
    padding: 6px 8px;
    vertical-align: top;
}

tr:nth-child(even) {
    background-color: #fafafa;
}

ul, ol {
    margin: 0.1in 0;
    padding-left: 0.3in;
}

li {
    margin-bottom: 0.05in;
}

hr {
    border: none;
    border-top: 1px solid #ccc;
    margin: 0.2in 0;
}

a {
    color: #0066cc;
    text-decoration: underline;
}

blockquote {
    border-left: 3px solid #ccc;
    margin: 0.1in 0;
    padding-left: 0.1in;
    color: #666;
}

strong {
    font-weight: bold;
}

em {
    font-style: italic;
}
"""


def _embedded_only():
    """
    Build a fetcher that loads data: addresses and refuses all others.

    Reports contain text typed into Airtable, and Markdown passes HTML through.
    Without this, a table name such as <img src="file:///..."> could put a
    local file, or an answer from the local network, into the PDF.
    """
    from weasyprint.urls import URLFetcher
    return URLFetcher(allowed_protocols={"data"})


class MarkdownToPDFConverter:
    """
    Converts markdown files to PDF format using weasyprint.

    Features:
    - Full markdown support (headers, code blocks, tables, lists)
    - Bold and italic text rendering
    - Clickable links
    - Professional formatting
    - Embedded (data:) images; files and web addresses are not loaded

    Usage:
        converter = MarkdownToPDFConverter()
        converter.convert("reports/ACTION_PLAN.md", "reports/ACTION_PLAN.pdf")
    """

    def __init__(self, custom_css: Optional[str] = None):
        """
        Initialize the converter.

        Args:
            custom_css: Optional custom CSS to override default styling
        """
        global WEASYPRINT_AVAILABLE, MARKDOWN_AVAILABLE, HTML, CSS, markdown

        # Try to import weasyprint on first use
        if not WEASYPRINT_AVAILABLE:
            try:
                from weasyprint import HTML as _HTML, CSS as _CSS
                HTML = _HTML
                CSS = _CSS
                WEASYPRINT_AVAILABLE = True
            except ImportError:
                raise ImportError(
                    "weasyprint is required for PDF generation.\n"
                    "Install it with: pip install weasyprint\n"
                    "Or: pip install -e '.[pdf]'\n\n"
                    "Note: weasyprint requires system dependencies (Pango).\n"
                    "  macOS: brew install pango\n"
                    "  Ubuntu: apt-get install libpango-1.0-0 libpangoft2-1.0-0"
                )

        # Try to import markdown on first use
        if not MARKDOWN_AVAILABLE:
            try:
                import markdown as _markdown
                markdown = _markdown
                MARKDOWN_AVAILABLE = True
            except ImportError:
                raise ImportError(
                    "markdown is required for PDF generation.\n"
                    "Install it with: pip install markdown\n"
                    "Or: pip install -e '.[pdf]'"
                )

        self.css = custom_css or PDF_CSS

    def convert(self, markdown_path: str, output_path: Optional[str] = None) -> str:
        """
        Convert markdown file to PDF.

        Args:
            markdown_path: Path to markdown file
            output_path: Path for output PDF file (defaults to same path with .pdf extension)

        Returns:
            Path to generated PDF file
        """
        logger.info(f"Converting {markdown_path} to PDF...")

        # Read markdown file
        md_file = Path(markdown_path)
        if not md_file.exists():
            raise FileNotFoundError(f"Markdown file not found: {markdown_path}")

        with open(md_file, 'r', encoding='utf-8') as f:
            markdown_content = f.read()

        # Determine output path
        if output_path is None:
            output_path = str(md_file.with_suffix('.pdf'))
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # Convert markdown to HTML with extensions
        html_content = markdown.markdown(
            markdown_content,
            extensions=[
                'tables',           # Support for tables
                'fenced_code',      # Support for ```code blocks```
                'codehilite',       # Syntax highlighting for code
                'nl2br',            # Convert newlines to <br>
                'sane_lists',       # Better list handling
            ]
        )

        # Wrap in full HTML document with CSS
        full_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        {self.css}
    </style>
</head>
<body>
    {html_content}
</body>
</html>
"""

        # Generate PDF using weasyprint
        HTML(string=full_html, url_fetcher=_embedded_only()).write_pdf(str(output_file))

        logger.info(f"✓ PDF generated: {output_file}")
        return str(output_file)


def convert_markdown_to_pdf(markdown_path: str, output_path: Optional[str] = None) -> str:
    """
    Convenience function to convert markdown to PDF.

    Args:
        markdown_path: Path to markdown file
        output_path: Path for output PDF file (defaults to same path with .pdf extension)

    Returns:
        Path to generated PDF file
    """
    converter = MarkdownToPDFConverter()
    return converter.convert(markdown_path, output_path)
