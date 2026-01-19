#!/usr/bin/env python3
"""
CLI script to generate MIGRATION_PLAN.md for table consolidation.

Usage:
    # Generate migration plan
    python -m airtable_utils.scripts.run_migration_plan_generator \
        --source "Source Table" \
        --target "Target Table"

    # Specify custom output path
    python -m airtable_utils.scripts.run_migration_plan_generator \
        --source "Contacts Old" \
        --target "Contacts New" \
        --output reports/CONTACTS_MIGRATION_PLAN.md

    # Generate with PDF
    python -m airtable_utils.scripts.run_migration_plan_generator \
        --source "Source Table" \
        --target "Target Table" \
        --pdf
"""

import argparse
import sys
from pathlib import Path

from ..core import Config, setup_logging
from ..reporting import MigrationPlanGenerator

# Optional PDF conversion
try:
    from ..reporting.markdown_to_pdf import convert_markdown_to_pdf
    PDF_AVAILABLE = True
except ImportError:
    convert_markdown_to_pdf = None
    PDF_AVAILABLE = False

logger = setup_logging(__name__)


def main():
    """Main entry point for migration plan generator CLI."""
    parser = argparse.ArgumentParser(
        description="Generate MIGRATION_PLAN.md for table consolidation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--source",
        required=True,
        help="Source table name (to migrate from)",
    )

    parser.add_argument(
        "--target",
        required=True,
        help="Target table name (to migrate to)",
    )

    parser.add_argument(
        "--output",
        help="Output file path (default: reports/SOURCE_MIGRATION_PLAN.md)",
    )

    parser.add_argument(
        "--pdf",
        action="store_true",
        help="Also generate PDF version",
    )

    args = parser.parse_args()

    try:
        # Default output path
        if not args.output:
            safe_name = args.source.replace(" ", "_").replace("/", "_")
            args.output = f"reports/{safe_name}_MIGRATION_PLAN.md"

        # Initialize config
        logger.info("Initializing Migration Plan Generator...")
        config = Config.for_airtable_only()

        # Initialize generator
        generator = MigrationPlanGenerator(
            source_table=args.source,
            target_table=args.target,
            config=config
        )

        # Analyze tables
        logger.info(f"Analyzing migration: {args.source} → {args.target}")
        generator.analyze()

        # Generate plan
        output_path = generator.generate_plan(args.output)
        logger.info(f"✓ Migration plan generated: {output_path}")

        # Generate PDF if requested
        if args.pdf:
            if not PDF_AVAILABLE:
                logger.warning("PDF generation not available. Install weasyprint:")
                logger.warning("  pip install weasyprint markdown")
                logger.warning("  Or: pip install -e '.[pdf]'")
                logger.warning("Note: weasyprint requires system dependencies (Pango).")
                logger.warning("  macOS: brew install pango")
                logger.warning("  Ubuntu: apt-get install libpango-1.0-0")
            else:
                logger.info("Generating PDF version...")
                pdf_path = convert_markdown_to_pdf(output_path)
                logger.info(f"✓ PDF generated: {pdf_path}")

        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Source table: {args.source} ({generator.source_count:,} records)")
        logger.info(f"Target table: {args.target} ({generator.target_count:,} records)")
        logger.info(f"Common fields: {len(generator.common_fields)}")
        logger.info(f"Missing fields: {len(generator.missing_fields)}")
        logger.info(f"\nMigration plan saved to: {output_path}")
        if args.pdf:
            logger.info(f"PDF version saved to: {pdf_path}")
        logger.info("\nNext steps:")
        logger.info("1. Review the migration plan with stakeholders")
        logger.info("2. Create missing fields in target table")
        logger.info("3. Test migration script in sandbox")
        logger.info("4. Schedule cutover date")

        return 0

    except KeyboardInterrupt:
        logger.info("\n\nInterrupted by user")
        return 130

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
