#!/usr/bin/env python3
"""
CLI script to convert markdown files to PDF.

Usage:
    # Convert a single markdown file
    python -m airtable_utils.scripts.run_markdown_to_pdf reports/ACTION_PLAN.md

    # Convert with custom output path
    python -m airtable_utils.scripts.run_markdown_to_pdf \
        reports/ACTION_PLAN.md \
        --output reports/ACTION_PLAN.pdf

    # Convert all markdown files in a directory
    python -m airtable_utils.scripts.run_markdown_to_pdf reports/*.md
"""

import argparse
import sys
from pathlib import Path
import glob

from ..core import setup_logging
from ..reporting.markdown_to_pdf import convert_markdown_to_pdf

logger = setup_logging(__name__)


def main():
    """Main entry point for markdown to PDF converter CLI."""
    parser = argparse.ArgumentParser(
        description="Convert markdown files to PDF",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "markdown_files",
        nargs="+",
        help="Markdown file(s) to convert (supports wildcards)",
    )

    parser.add_argument(
        "--output",
        help="Output PDF path (only for single file conversion)",
    )

    args = parser.parse_args()

    try:
        # Expand wildcards
        all_files = []
        for pattern in args.markdown_files:
            expanded = glob.glob(pattern)
            if expanded:
                all_files.extend(expanded)
            else:
                # Not a wildcard, add as is
                all_files.append(pattern)

        # Filter to only .md files
        md_files = [f for f in all_files if f.endswith('.md')]

        if not md_files:
            logger.error("No markdown files found")
            return 1

        # Check if output specified for multiple files
        if args.output and len(md_files) > 1:
            logger.error("Cannot specify --output when converting multiple files")
            return 1

        logger.info(f"Converting {len(md_files)} markdown file(s) to PDF...")

        success_count = 0
        error_count = 0

        for md_file in md_files:
            try:
                # Check if file exists
                if not Path(md_file).exists():
                    logger.error(f"File not found: {md_file}")
                    error_count += 1
                    continue

                # Convert
                output_path = args.output if args.output else None
                pdf_path = convert_markdown_to_pdf(md_file, output_path)
                logger.info(f"✓ Converted: {md_file} → {pdf_path}")
                success_count += 1

            except Exception as e:
                logger.error(f"✗ Error converting {md_file}: {e}")
                error_count += 1

        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Total files: {len(md_files)}")
        logger.info(f"Successful: {success_count}")
        logger.info(f"Errors: {error_count}")

        return 0 if error_count == 0 else 1

    except KeyboardInterrupt:
        logger.info("\n\nInterrupted by user")
        return 130

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
