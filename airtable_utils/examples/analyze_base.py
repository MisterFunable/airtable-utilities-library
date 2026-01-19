#!/usr/bin/env python3
"""
Example: Complete Base Analysis

This script demonstrates how to use the new reporting utilities
to analyze your Airtable base schema and link usage.
"""

from airtable_utils import SchemaInspector, LinkAnalyzer, AutomationDocumenter


def main():
    """Run complete base analysis."""

    print("=" * 80)
    print("AIRTABLE BASE ANALYSIS")
    print("=" * 80)

    # 1. Schema Inspection
    print("\n1. Inspecting schema...")
    print("-" * 80)

    inspector = SchemaInspector()
    inspector.generate_report()

    # Save reports
    inspector.save_csv("reports/schema_report")

    # Print link map
    inspector.print_link_map()

    # Show statistics
    stats = inspector.get_link_statistics()
    print("\nLink Statistics:")
    for key, value in stats.items():
        print(f"  {key.replace('_', ' ').title()}: {value}")

    # 2. Link Usage Analysis
    print("\n\n2. Analyzing link usage...")
    print("-" * 80)

    analyzer = LinkAnalyzer()
    analyzer.analyze()

    # Save reports
    analyzer.save_report("reports/link_analysis")

    # Print issues
    analyzer.print_issues()

    # Show summary
    summary = analyzer.get_summary()
    print("\nSummary:")
    for key, value in summary.items():
        print(f"  {key.replace('_', ' ').title()}: {value}")

    # 3. Automation Documentation
    print("\n\n3. Documenting automations...")
    print("-" * 80)

    documenter = AutomationDocumenter()

    # Check if config exists, otherwise create template
    import os
    if not os.path.exists("automations.yaml"):
        print("Creating automation template...")
        documenter.create_automation_template("automations.yaml")
        print("Edit automations.yaml to document your automations, then re-run this script.")
    else:
        print("Loading automation configuration...")
        documenter.load_automations("automations.yaml")

        # Validate
        validation = documenter.validate_references()
        if validation["invalid_tables"]:
            print(f"⚠️  {len(validation['invalid_tables'])} validation issues found")
        else:
            print("✅ All automation references validated")

        # Generate documentation
        documenter.generate_markdown("reports/automations.md")
        print("Automation documentation saved to reports/automations.md")

    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)
    print("\nReports saved to:")
    print("  - reports/schema_report_fields.csv")
    print("  - reports/schema_report_links.csv")
    print("  - reports/link_analysis_usage.csv")
    print("  - reports/link_analysis_duplicates.csv")
    print("  - reports/link_analysis_unused.csv")
    print("  - reports/automations.md (if automations.yaml exists)")


if __name__ == "__main__":
    main()
