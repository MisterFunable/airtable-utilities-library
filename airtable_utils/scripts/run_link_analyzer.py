#!/usr/bin/env python3
"""
CLI for Airtable Link Usage Analyzer.

Analyzes linked record field usage to find duplicates and unused links.

Usage:
    python -m airtable_utils.scripts.run_link_analyzer --output link_analysis
    python -m airtable_utils.scripts.run_link_analyzer --print-issues
"""

import argparse
import sys

from ..reporting import LinkAnalyzer


def main():
    parser = argparse.ArgumentParser(
        description='Analyze linked record field usage in Airtable',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze and save reports
  python -m airtable_utils.scripts.run_link_analyzer --output reports/link_analysis

  # Print issues to console
  python -m airtable_utils.scripts.run_link_analyzer --print-issues

  # Show summary only
  python -m airtable_utils.scripts.run_link_analyzer --summary
        """
    )

    parser.add_argument(
        '--output',
        '-o',
        help='Base path for output CSV files (creates _usage.csv, _duplicates.csv, _unused.csv)'
    )
    parser.add_argument(
        '--print-issues',
        action='store_true',
        help='Print duplicate and unused link fields to console'
    )
    parser.add_argument(
        '--summary',
        action='store_true',
        help='Show summary statistics'
    )

    args = parser.parse_args()

    try:
        analyzer = LinkAnalyzer()

        print("Analyzing linked record field usage...")
        print("This may take a while for large bases...\n")

        analyzer.analyze()

        if args.output:
            usage_path, duplicates_path, unused_path = analyzer.save_report(args.output)
            print(f"\nReports saved:")
            print(f"  - Usage: {usage_path}")
            print(f"  - Duplicates: {duplicates_path}")
            print(f"  - Unused: {unused_path}")

        if args.print_issues or not args.output:
            analyzer.print_issues()

        if args.summary or not (args.output or args.print_issues):
            print("\nSummary:")
            print("-" * 40)
            summary = analyzer.get_summary()
            for key, value in summary.items():
                label = key.replace("_", " ").title()
                print(f"  {label}: {value}")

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
