#!/usr/bin/env python3
"""
CLI for Airtable Automation Documenter.

Documents automations and generates markdown documentation.

Usage:
    python -m airtable_utils.scripts.run_automation_documenter --template
    python -m airtable_utils.scripts.run_automation_documenter --config automations.yaml --output docs/automations.md
"""

import argparse
import sys

from ..reporting import AutomationDocumenter


def main():
    parser = argparse.ArgumentParser(
        description='Document Airtable automations with markdown reports',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Create a template configuration file
  python -m airtable_utils.scripts.run_automation_documenter --template

  # Generate documentation from config
  python -m airtable_utils.scripts.run_automation_documenter \\
      --config automations.yaml --output docs/automations.md

  # Validate automation references
  python -m airtable_utils.scripts.run_automation_documenter \\
      --config automations.yaml --validate

  # Scan base for potential automations
  python -m airtable_utils.scripts.run_automation_documenter --scan
        """
    )

    parser.add_argument(
        '--config',
        '-c',
        help='Path to automation configuration YAML file'
    )
    parser.add_argument(
        '--output',
        '-o',
        help='Path for output markdown documentation'
    )
    parser.add_argument(
        '--template',
        action='store_true',
        help='Create a template automation configuration file'
    )
    parser.add_argument(
        '--template-output',
        default='automations_template.yaml',
        help='Path for template file (default: automations_template.yaml)'
    )
    parser.add_argument(
        '--validate',
        action='store_true',
        help='Validate automation references against base'
    )
    parser.add_argument(
        '--scan',
        action='store_true',
        help='Scan base for potential automations (formulas, rollups)'
    )

    args = parser.parse_args()

    try:
        documenter = AutomationDocumenter()

        # Create template
        if args.template:
            template_path = documenter.create_automation_template(args.template_output)
            print(f"Template created at: {template_path}")
            print("\nEdit this file to document your automations, then run:")
            print(f"  python -m airtable_utils.scripts.run_automation_documenter --config {template_path} --output docs/automations.md")
            sys.exit(0)

        # Scan base
        if args.scan:
            print("Scanning base for potential automations...\n")
            inferred = documenter.scan_base_for_automations()

            if inferred:
                print(f"Found {len(inferred)} potential automations:\n")
                for item in inferred:
                    print(f"  - {item['name']}")
                    print(f"    Type: {item['type']}")
                    print(f"    Table: {item['table']}")
                    if 'field' in item:
                        print(f"    Field: {item['field']}")
                    print()
            else:
                print("No potential automations detected.")

            sys.exit(0)

        # Load and process config
        if not args.config:
            print("Error: --config is required (or use --template to create one)")
            print("\nRun with --help for usage examples")
            sys.exit(1)

        print(f"Loading automations from: {args.config}")
        documenter.load_automations(args.config)

        # Validate
        if args.validate or args.output:
            print("Validating automation references...")
            validation = documenter.validate_references()

            if validation["invalid_tables"]:
                print(f"\n⚠️  Found {len(validation['invalid_tables'])} validation issues:")
                for issue in validation["invalid_tables"]:
                    print(f"  - {issue['automation']}: {issue['issue']} (table: {issue['table']})")
                print()

                if args.validate:
                    sys.exit(1)
            else:
                print("✅ All references validated successfully\n")

        # Generate markdown
        if args.output:
            print(f"Generating documentation...")
            doc_path = documenter.generate_markdown(args.output)
            print(f"Documentation saved to: {doc_path}")

            # Also generate diagram
            diagram = documenter.generate_diagram_mermaid()
            print("\nMermaid diagram:")
            print(diagram)

        sys.exit(0)

    except FileNotFoundError as e:
        print(f"File not found: {e}")
        sys.exit(1)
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
