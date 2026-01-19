"""
Common utility functions for Airtable automation tools.
"""

import sys
import logging
from datetime import datetime
from typing import List, Optional


def setup_logging(
    name: str = __name__,
    level: str = "INFO",
    log_file: Optional[str] = None,
    log_format: str = "%(asctime)s - %(levelname)s - %(message)s"
) -> logging.Logger:
    """
    Set up logging with console and optional file output.

    Args:
        name: Logger name
        level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional path to log file
        log_format: Log message format string

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    log_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(log_level)

    # Clear existing handlers to avoid duplicates
    logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(logging.Formatter(log_format))
    logger.addHandler(console_handler)

    # Optional file handler
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(logging.Formatter(log_format))
        logger.addHandler(file_handler)

    return logger


def format_date(value: str, output_format: str = "%Y-%m-%d") -> Optional[str]:
    """
    Parse and format a date string for Airtable.

    Supports multiple input formats commonly found in CSV exports.

    Args:
        value: Date string to parse
        output_format: Desired output format

    Returns:
        Formatted date string or None if parsing fails
    """
    if not value:
        return None

    value = value.strip()

    input_formats = [
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y/%m/%d",
        "%d-%m-%Y",
        "%m-%d-%Y",
    ]

    for fmt in input_formats:
        try:
            dt = datetime.strptime(value, fmt)
            return dt.strftime(output_format)
        except ValueError:
            continue

    return None


def parse_multi_value(
    value: str,
    separators: str = ",\n",
    strip_whitespace: bool = True
) -> List[str]:
    """
    Parse a multi-value string into a list.

    Handles comma-separated, newline-separated, or mixed formats.

    Args:
        value: String containing multiple values
        separators: Characters to use as separators
        strip_whitespace: If True, strip whitespace from each value

    Returns:
        List of parsed values (empty strings filtered out)
    """
    if not value:
        return []

    # Replace all separator characters with a common delimiter
    result = value
    for sep in separators:
        result = result.replace(sep, "|")

    # Split and optionally strip
    parts = result.split("|")
    if strip_whitespace:
        parts = [p.strip() for p in parts]

    # Filter out empty strings
    return [p for p in parts if p]


def sanitize_text(text: str, encoding: str = "latin-1") -> str:
    """
    Sanitize text for safe output (e.g., PDF generation).

    Replaces problematic characters and encodes safely.

    Args:
        text: Input text to sanitize
        encoding: Target encoding for compatibility

    Returns:
        Sanitized text string
    """
    if not isinstance(text, str):
        return ""

    # Replace common problematic characters
    replacements = {
        "\u2013": "-",  # en dash
        "\u2014": "--",  # em dash
        "\u2018": "'",  # left single quote
        "\u2019": "'",  # right single quote
        "\u201c": '"',  # left double quote
        "\u201d": '"',  # right double quote
        "\u2026": "...",  # ellipsis
        "\u00a0": " ",  # non-breaking space
    }

    for char, replacement in replacements.items():
        text = text.replace(char, replacement)

    # Encode and decode to handle remaining problematic characters
    return text.encode(encoding, "replace").decode(encoding)


def batch_list(items: List, batch_size: int = 10) -> List[List]:
    """
    Split a list into batches of specified size.

    Useful for batch API operations.

    Args:
        items: List to split
        batch_size: Maximum items per batch

    Returns:
        List of batches (each batch is a list)
    """
    return [items[i:i + batch_size] for i in range(0, len(items), batch_size)]


def safe_get(data: dict, *keys, default=None):
    """
    Safely get a nested value from a dictionary.

    Args:
        data: Dictionary to traverse
        *keys: Keys to follow in order
        default: Default value if path doesn't exist

    Returns:
        Value at path or default
    """
    result = data
    for key in keys:
        if isinstance(result, dict):
            result = result.get(key)
        else:
            return default
        if result is None:
            return default
    return result
