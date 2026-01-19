#!/usr/bin/env python3
"""
Example script demonstrating report generation workflow.

This script shows how to:
1. Generate ACTION_PLAN.md from CSV analysis
2. Generate MIGRATION_PLAN.md for table consolidation
3. Convert markdown reports to PDF

Usage:
    python airtable_utils/examples/generate_reports.py
"""

from pathlib import Path
from airtable_utils import (
    ActionPlanGenerator,
    MigrationPlanGenerator,
    convert_markdown_to_pdf
)


def generate_action_plan():
    """Generate ACTION_PLAN.md from CSV analysis."""
    print("\n" + "=" * 80)
    print("GENERATING ACTION PLAN")
    print("=" * 80 + "\n")

    # Initialize generator
    generator = ActionPlanGenerator(reports_dir="reports")

    # Analyze CSV reports
    print("Analyzing CSV reports...")
    generator.analyze()

    # Generate action plan
    output_path = generator.generate_plan("reports/ACTION_PLAN.md")
    print(f"\n✓ Action plan generated: {output_path}")

    return output_path


def generate_migration_plan(source_table, target_table):
    """Generate MIGRATION_PLAN.md for table consolidation."""
    print("\n" + "=" * 80)
    print("GENERATING MIGRATION PLAN")
    print("=" * 80 + "\n")

    # Initialize generator
    generator = MigrationPlanGenerator(
        source_table=source_table,
        target_table=target_table
    )

    # Analyze tables
    print(f"Analyzing migration: {source_table} → {target_table}")
    generator.analyze()

    # Generate migration plan
    safe_name = source_table.replace(" ", "_").replace("/", "_")
    output_path = generator.generate_plan(f"reports/{safe_name}_MIGRATION_PLAN.md")
    print(f"\n✓ Migration plan generated: {output_path}")

    return output_path


def convert_to_pdf(markdown_path):
    """Convert markdown file to PDF."""
    print("\n" + "=" * 80)
    print("CONVERTING TO PDF")
    print("=" * 80 + "\n")

    pdf_path = convert_markdown_to_pdf(markdown_path)
    print(f"\n✓ PDF generated: {pdf_path}")

    return pdf_path


def main():
    """Main execution."""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                       Airtable Report Generation Example                      ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """)

    try:
        # Step 1: Generate action plan
        action_plan_path = generate_action_plan()

        # Step 2: Generate migration plan (example - adjust table names as needed)
        # Uncomment and adjust the following lines if you want to generate a migration plan:
        # migration_plan_path = generate_migration_plan(
        #     source_table="Source Table",
        #     target_table="Target Table"
        # )

        # Step 3: Convert to PDF
        print("\nWould you like to convert reports to PDF? (requires weasyprint)")
        print("If weasyprint is not installed, run: pip install weasyprint markdown")

        action_plan_pdf = convert_to_pdf(action_plan_path)

        # If migration plan was generated, convert it too:
        # migration_plan_pdf = convert_to_pdf(migration_plan_path)

        # Summary
        print("\n" + "=" * 80)
        print("SUMMARY")
        print("=" * 80)
        print("\n✓ All reports generated successfully!")
        print("\nGenerated files:")
        print(f"  - {action_plan_path}")
        print(f"  - {action_plan_pdf}")
        # print(f"  - {migration_plan_path}")
        # print(f"  - {migration_plan_pdf}")

        print("\nNext steps:")
        print("  1. Review the ACTION_PLAN.md")
        print("  2. Prioritize actions with stakeholders")
        print("  3. Execute P0 actions first")
        print("  4. Generate migration plans for specific table consolidations")

    except ImportError as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure weasyprint and markdown are installed:")
        print("  pip install weasyprint markdown")
        print("\nOr install with PDF support:")
        print("  pip install -e '.[pdf]'")

    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure you've run the analysis commands first:")
        print("  airtable-schema --output reports/schema")
        print("  airtable-links --output reports/link_analysis")
        print("  airtable-stats --output reports/usage.csv")
        print("\nOr run all at once:")
        print("  make analyze")

    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
