#!/usr/bin/env python3
"""
CLI script to generate comprehensive table documentation.

Usage:
    # Generate documentation for all tables
    python -m airtable_utils.scripts.run_table_documenter

    # Generate documentation for specific tables
    python -m airtable_utils.scripts.run_table_documenter --tables "Contacts" "Companies" "Projects"
"""

import argparse
import sys
from pathlib import Path

from ..core import Config, setup_logging
from ..reporting import TableDocumenter

logger = setup_logging(__name__)


def main():
    """Main entry point for table documenter CLI."""
    parser = argparse.ArgumentParser(
        description="Generate comprehensive documentation for Airtable tables",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--tables",
        nargs="+",
        help="Specific table names to document (space-separated). If not specified, documents all tables.",
    )

    parser.add_argument(
        "--output-dir",
        default="reports/tables",
        help="Output directory for markdown reports (default: reports/tables)",
    )

    parser.add_argument(
        "--backup-dir",
        default="backups/views",
        help="Output directory for view backups (default: backups/views)",
    )

    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Skip backing up view configurations",
    )

    parser.add_argument(
        "--no-index",
        action="store_true",
        help="Skip generating index file",
    )

    args = parser.parse_args()

    try:
        # Initialize config and documenter
        logger.info("Initializing Table Documenter...")
        config = Config.for_airtable_only()
        documenter = TableDocumenter(config)

        # Determine which tables to document
        if args.tables:
            table_names = args.tables
            logger.info(f"Documenting {len(table_names)} specified tables")
        else:
            table_names = documenter.airtable.list_tables()
            logger.info(f"Documenting all {len(table_names)} tables")

        # Create output directories
        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        if not args.no_backup:
            backup_dir = Path(args.backup_dir)
            backup_dir.mkdir(parents=True, exist_ok=True)

        # Generate reports
        reports = {}

        for i, table_name in enumerate(table_names, 1):
            logger.info(f"\n{'='*80}")
            logger.info(f"Processing {i}/{len(table_names)}: {table_name}")
            logger.info(f"{'='*80}\n")

            try:
                # Generate markdown report
                report_path = documenter.generate_markdown_report(
                    table_name,
                    str(output_dir)
                )
                reports[table_name] = report_path
                logger.info(f"✓ Report generated: {report_path}")

                # Backup views if requested
                if not args.no_backup:
                    backup_path = documenter.backup_views(
                        table_name,
                        str(args.backup_dir)
                    )
                    logger.info(f"✓ Views backed up: {backup_path}")

            except Exception as e:
                logger.error(f"✗ Error processing {table_name}: {e}")
                reports[table_name] = f"ERROR: {e}"

        # Generate index file
        if not args.no_index:
            logger.info(f"\n{'='*80}")
            logger.info("Generating INDEX.md...")
            logger.info(f"{'='*80}\n")

            index_path = documenter.generate_index(str(output_dir), reports)
            logger.info(f"✓ Index generated: {index_path}")

        # Summary
        logger.info(f"\n{'='*80}")
        logger.info("SUMMARY")
        logger.info(f"{'='*80}\n")

        success_count = sum(1 for v in reports.values() if not v.startswith("ERROR"))
        error_count = len(reports) - success_count

        logger.info(f"Total tables processed: {len(reports)}")
        logger.info(f"Successful: {success_count}")
        logger.info(f"Errors: {error_count}")
        logger.info(f"\nReports saved to: {output_dir}")

        if not args.no_backup:
            logger.info(f"View backups saved to: {args.backup_dir}")

        if error_count > 0:
            logger.warning(f"\nWarning: {error_count} tables had errors")
            for table_name, result in reports.items():
                if result.startswith("ERROR"):
                    logger.error(f"  - {table_name}: {result}")

        return 0 if error_count == 0 else 1

    except KeyboardInterrupt:
        logger.info("\n\nInterrupted by user")
        return 130

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
