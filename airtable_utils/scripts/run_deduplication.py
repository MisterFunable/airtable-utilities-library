#!/usr/bin/env python3
"""
CLI for Airtable Deduplication.

Finds and consolidates duplicate records based on a unique field.

Usage:
    python -m airtable_utils.scripts.run_deduplication --table Engineers --field Email --dry-run
"""

import argparse
import sys

from ..data_quality import Deduplicator


def main():
    parser = argparse.ArgumentParser(
        description='Deduplicate Airtable records',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry run to see duplicates
  python -m airtable_utils.scripts.run_deduplication \\
      --table Engineers --field Email --dry-run

  # Deduplicate and update linked tables
  python -m airtable_utils.scripts.run_deduplication \\
      --table Engineers --field Email \\
      --linked-table "Projects:Engineer" \\
      --linked-table "Tasks:Engineer"
        """
    )

    parser.add_argument(
        '--table',
        required=True,
        help='Table to deduplicate'
    )
    parser.add_argument(
        '--field',
        required=True,
        help='Unique field to identify duplicates'
    )
    parser.add_argument(
        '--linked-table',
        action='append',
        dest='linked_tables',
        help='Linked table to update (format: TableName:FieldName)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be done without making changes'
    )
    parser.add_argument(
        '--no-delete',
        action='store_true',
        help='Do not delete duplicate records (only update links)'
    )

    args = parser.parse_args()

    try:
        dedup = Deduplicator(
            table_name=args.table,
            unique_field=args.field
        )

        # Add linked tables
        if args.linked_tables:
            for linked in args.linked_tables:
                parts = linked.split(':')
                if len(parts) != 2:
                    print(f"Invalid linked table format: {linked}")
                    print("Expected format: TableName:FieldName")
                    sys.exit(1)
                dedup.add_linked_table(parts[0], parts[1])

        stats = dedup.run(
            dry_run=args.dry_run,
            delete_duplicates=not args.no_delete
        )

        sys.exit(0)

    except EnvironmentError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
