#!/usr/bin/env python3
"""
CLI for Airtable Schema Inspector.

Generates reports on table schemas, fields, and linked relationships.

Usage:
    python -m airtable_utils.scripts.run_schema_inspector --output schema_report
    python -m airtable_utils.scripts.run_schema_inspector --print-links
"""

import argparse
import sys

from ..reporting import SchemaInspector


def main():
    parser = argparse.ArgumentParser(
        description='Inspect Airtable base schema and generate reports',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate CSV reports of fields and links
  python -m airtable_utils.scripts.run_schema_inspector --output reports/schema

  # Print link map to console
  python -m airtable_utils.scripts.run_schema_inspector --print-links

  # Show field type summary
  python -m airtable_utils.scripts.run_schema_inspector --field-types
        """
    )

    parser.add_argument(
        '--output',
        '-o',
        help='Base path for output CSV files (creates _fields.csv and _links.csv)'
    )
    parser.add_argument(
        '--print-links',
        action='store_true',
        help='Print visual link map to console'
    )
    parser.add_argument(
        '--field-types',
        action='store_true',
        help='Show summary of field types'
    )
    parser.add_argument(
        '--stats',
        action='store_true',
        help='Show link statistics'
    )

    args = parser.parse_args()

    try:
        inspector = SchemaInspector()

        print("Inspecting Airtable base schema...")
        inspector.generate_report()

        if args.output:
            inspector.save_csv(args.output)
            print(f"\nReports saved to {args.output}_*.csv")

        if args.print_links:
            inspector.print_link_map()

        if args.field_types:
            print("\nField Type Summary:")
            print("-" * 40)
            type_summary = inspector.get_field_type_summary()
            for field_type, count in sorted(type_summary.items(), key=lambda x: x[1], reverse=True):
                print(f"  {field_type}: {count}")

        if args.stats:
            print("\nLink Statistics:")
            print("-" * 40)
            stats = inspector.get_link_statistics()
            for key, value in stats.items():
                label = key.replace("_", " ").title()
                print(f"  {label}: {value}")

        # Show tables without links
        tables_no_links = inspector.find_tables_without_links()
        if tables_no_links:
            print(f"\nTables without link fields ({len(tables_no_links)}):")
            for table in tables_no_links:
                print(f"  - {table}")

        sys.exit(0)

    except EnvironmentError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
