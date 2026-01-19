#!/usr/bin/env python3
"""
CLI for Airtable Table Statistics.

Generates usage reports for Airtable bases.

Usage:
    python -m airtable_utils.scripts.run_table_stats
    python -m airtable_utils.scripts.run_table_stats --output usage.csv
"""

import argparse
import sys

from ..reporting import TableStats


def main():
    parser = argparse.ArgumentParser(
        description='Generate Airtable usage statistics',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Print statistics to console
  python -m airtable_utils.scripts.run_table_stats

  # Save to CSV file
  python -m airtable_utils.scripts.run_table_stats --output usage_report.csv
        """
    )

    parser.add_argument(
        '--output',
        '-o',
        help='Output CSV file path'
    )

    args = parser.parse_args()

    try:
        stats = TableStats()
        stats.generate_report()
        stats.print_report()

        if args.output:
            stats.save_csv(args.output)

        sys.exit(0)

    except EnvironmentError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
