#!/usr/bin/env python3
"""
CLI script to generate ACTION_PLAN.md from CSV analysis.

Usage:
    # Generate action plan from default reports/ directory
    python -m airtable_utils.scripts.run_action_plan_generator

    # Specify custom reports directory
    python -m airtable_utils.scripts.run_action_plan_generator --reports-dir custom_reports/

    # Generate and convert to PDF
    python -m airtable_utils.scripts.run_action_plan_generator --pdf
"""

import argparse
import sys
from pathlib import Path

from ..core import setup_logging
from ..reporting import ActionPlanGenerator

# Optional PDF conversion
try:
    from ..reporting.markdown_to_pdf import convert_markdown_to_pdf
    PDF_AVAILABLE = True
except ImportError:
    convert_markdown_to_pdf = None
    PDF_AVAILABLE = False

logger = setup_logging(__name__)


def main():
    """Main entry point for action plan generator CLI."""
    parser = argparse.ArgumentParser(
        description="Generate ACTION_PLAN.md from CSV analysis reports",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--reports-dir",
        default="reports",
        help="Directory containing CSV reports (default: reports)",
    )

    parser.add_argument(
        "--output",
        default="reports/ACTION_PLAN.md",
        help="Output file path (default: reports/ACTION_PLAN.md)",
    )

    parser.add_argument(
        "--pdf",
        action="store_true",
        help="Also generate PDF version",
    )

    args = parser.parse_args()

    try:
        # Check if reports directory exists
        reports_dir = Path(args.reports_dir)
        if not reports_dir.exists():
            logger.error(f"Reports directory not found: {reports_dir}")
            logger.info("Run analysis first: make analyze")
            return 1

        # Initialize generator
        logger.info("Initializing Action Plan Generator...")
        generator = ActionPlanGenerator(str(reports_dir))

        # Analyze CSV reports
        generator.analyze()

        # Generate plan
        output_path = generator.generate_plan(args.output)
        logger.info(f"✓ Action plan generated: {output_path}")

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
        logger.info(f"Action plan saved to: {output_path}")
        if args.pdf:
            logger.info(f"PDF version saved to: {pdf_path}")
        logger.info("\nNext steps:")
        logger.info("1. Review the action plan")
        logger.info("2. Prioritize actions with stakeholders")
        logger.info("3. Execute P0 actions first")
        logger.info("4. Re-run analysis after changes")

        return 0

    except KeyboardInterrupt:
        logger.info("\n\nInterrupted by user")
        return 130

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
