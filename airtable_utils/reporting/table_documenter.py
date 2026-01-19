"""
Table Documenter for Airtable.

Generates comprehensive documentation for each table in the base,
including field details, views, relationships, and diagrams.
"""

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
from datetime import datetime

from ..core import Config, AirtableClient, setup_logging

logger = setup_logging(__name__)


class TableDocumenter:
    """
    Generates comprehensive documentation for Airtable tables.

    Features:
    - Table overview with metadata
    - Complete field documentation with type-specific settings
    - View configurations and filters
    - Link relationships (inbound and outbound)
    - Mermaid diagrams for relationships
    - View backup to JSON

    Usage:
        documenter = TableDocumenter()
        documenter.document_table("Contacts", "reports/tables/")
        documenter.generate_all_reports("reports/tables/")
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize the Table Documenter.

        Args:
            config: Optional Config instance
        """
        self.config = config or Config.for_airtable_only()
        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

        # Cache for schema data
        self._table_schemas: Dict[str, Dict] = {}
        self._table_id_to_name: Dict[str, str] = {}
        self._link_relationships: Optional[Dict] = None

        # Load existing schema CSV data for reference
        self._load_schema_csvs()

    def _load_schema_csvs(self) -> None:
        """Load existing schema CSV files for additional context."""
        self._schema_fields = {}
        self._schema_links = {}
        self._record_counts = {}

        # Try to load schema_fields.csv
        fields_csv = Path("reports/schema_fields.csv")
        if fields_csv.exists():
            with open(fields_csv, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    table = row.get('Table', '')
                    if table not in self._schema_fields:
                        self._schema_fields[table] = []
                    self._schema_fields[table].append(row)

        # Try to load schema_links.csv
        links_csv = Path("reports/schema_links.csv")
        if links_csv.exists():
            with open(links_csv, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    source = row.get('Source Table', '')
                    if source not in self._schema_links:
                        self._schema_links[source] = []
                    self._schema_links[source].append(row)

        # Try to load usage.csv for record counts
        usage_csv = Path("reports/usage.csv")
        if usage_csv.exists():
            with open(usage_csv, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    table = row.get('Table', '')
                    if table and table != 'TOTAL':
                        try:
                            self._record_counts[table] = int(row.get('Records', 0))
                        except (ValueError, TypeError):
                            pass

    def _fetch_table_schema(self, table_name: str) -> Dict[str, Any]:
        """
        Fetch comprehensive schema information for a table.

        Args:
            table_name: Name of the table

        Returns:
            Dictionary with table schema information
        """
        if table_name in self._table_schemas:
            return self._table_schemas[table_name]

        try:
            table = self.airtable.get_table(table_name)
            schema = table.schema()

            # Get record count from cached usage data if available
            record_count = self._record_counts.get(table_name, "N/A (run table stats for exact count)")

            # Process fields
            fields_info = []
            for field in schema.fields:
                field_info = {
                    "name": field.name,
                    "type": field.type,
                    "id": field.id,
                    "description": getattr(field, "description", None),
                }

                # Extract type-specific options
                options = getattr(field, "options", None)
                if options:
                    field_info["options"] = self._extract_field_options(field.type, options)

                fields_info.append(field_info)

            # Process views
            views_info = []
            try:
                views = schema.views if hasattr(schema, 'views') else []
                for view in views:
                    view_info = {
                        "name": view.name,
                        "type": view.type,
                        "id": view.id,
                    }

                    # Try to get view configuration details
                    if hasattr(view, 'visible_field_ids'):
                        view_info["visible_field_ids"] = getattr(view, 'visible_field_ids', None)

                    views_info.append(view_info)
            except Exception as e:
                logger.warning(f"Could not fetch views for {table_name}: {e}")

            result = {
                "table_name": table_name,
                "table_id": schema.id,
                "record_count": record_count,
                "primary_field_id": getattr(schema, "primary_field_id", None),
                "fields": fields_info,
                "views": views_info,
                "created_time": getattr(schema, "created_time", None),
            }

            # Cache the result
            self._table_schemas[table_name] = result
            self._table_id_to_name[schema.id] = table_name

            return result

        except Exception as e:
            logger.error(f"Error fetching schema for {table_name}: {e}")
            return {
                "table_name": table_name,
                "error": str(e),
                "fields": [],
                "views": [],
            }

    def _extract_field_options(self, field_type: str, options: Any) -> Dict[str, Any]:
        """Extract field-specific options based on field type."""
        result = {}

        if field_type == "multipleRecordLinks":
            result["linked_table_id"] = getattr(options, "linked_table_id", None)
            result["is_reversed"] = getattr(options, "is_reversed", False)
            result["prefer_single"] = getattr(options, "prefers_single_record_link", False)
            result["inverse_link_field_id"] = getattr(options, "inverse_link_field_id", None)

        elif field_type in ("singleSelect", "multipleSelects"):
            choices = getattr(options, "choices", [])
            if choices:
                result["choices"] = [getattr(c, "name", str(c)) for c in choices]

        elif field_type == "formula":
            result["formula"] = getattr(options, "formula", None)
            result["result_type"] = getattr(options, "result_type", None)

        elif field_type == "rollup":
            result["field_id_in_linked_table"] = getattr(options, "field_id_in_linked_table", None)
            result["record_link_field_id"] = getattr(options, "record_link_field_id", None)
            result["result_type"] = getattr(options, "result_type", None)

        elif field_type == "lookup":
            result["field_id_in_linked_table"] = getattr(options, "field_id_in_linked_table", None)
            result["record_link_field_id"] = getattr(options, "record_link_field_id", None)

        elif field_type == "count":
            result["record_link_field_id"] = getattr(options, "record_link_field_id", None)

        elif field_type in ("date", "dateTime"):
            result["date_format"] = getattr(options, "date_format", None)
            result["time_format"] = getattr(options, "time_format", None)
            result["time_zone"] = getattr(options, "time_zone", None)

        elif field_type == "number":
            result["precision"] = getattr(options, "precision", None)

        elif field_type == "percent":
            result["precision"] = getattr(options, "precision", None)

        elif field_type == "currency":
            result["precision"] = getattr(options, "precision", None)
            result["symbol"] = getattr(options, "symbol", None)

        elif field_type == "rating":
            result["icon"] = getattr(options, "icon", None)
            result["max"] = getattr(options, "max", None)
            result["color"] = getattr(options, "color", None)

        return result

    def _build_link_relationships(self) -> Dict[str, Dict]:
        """
        Build comprehensive link relationships for all tables.

        Returns:
            Dictionary with 'outbound' and 'inbound' keys containing link info
        """
        if self._link_relationships:
            return self._link_relationships

        outbound = defaultdict(list)
        inbound = defaultdict(list)

        # Get all table schemas
        table_names = self.airtable.list_tables()
        for table_name in table_names:
            schema = self._fetch_table_schema(table_name)

            for field in schema.get("fields", []):
                if field["type"] == "multipleRecordLinks":
                    options = field.get("options", {})
                    target_table_id = options.get("linked_table_id")

                    if target_table_id:
                        target_table_name = self._table_id_to_name.get(target_table_id, "Unknown")

                        # Outbound link from this table
                        outbound[table_name].append({
                            "field_name": field["name"],
                            "field_id": field["id"],
                            "target_table": target_table_name,
                            "is_reversed": options.get("is_reversed", False),
                            "prefer_single": options.get("prefer_single", False),
                        })

                        # Inbound link to target table
                        inbound[target_table_name].append({
                            "field_name": field["name"],
                            "field_id": field["id"],
                            "source_table": table_name,
                            "is_reversed": options.get("is_reversed", False),
                        })

        self._link_relationships = {
            "outbound": dict(outbound),
            "inbound": dict(inbound),
        }

        return self._link_relationships

    def _generate_relationship_diagram(self, table_name: str) -> str:
        """
        Generate Mermaid diagram for table relationships.

        Args:
            table_name: Name of the table

        Returns:
            Mermaid diagram code
        """
        relationships = self._build_link_relationships()
        outbound = relationships["outbound"].get(table_name, [])
        inbound = relationships["inbound"].get(table_name, [])

        if not outbound and not inbound:
            return "No relationships found."

        lines = ["```mermaid", "graph LR"]

        # Sanitize table name for Mermaid
        def sanitize(name: str) -> str:
            return name.replace(" ", "_").replace("(", "").replace(")", "").replace("|", "").replace("-", "_")

        center_node = sanitize(table_name)
        lines.append(f"    {center_node}[\"{table_name}\"]")
        lines.append("")

        # Add inbound links (other tables pointing to this one)
        if inbound:
            lines.append("    %% Inbound Links (other tables link TO this table)")
            for link in inbound:
                source = sanitize(link["source_table"])
                lines.append(f"    {source}[\"{link['source_table']}\"] -->|{link['field_name']}| {center_node}")

        # Add outbound links (this table pointing to others)
        if outbound:
            lines.append("")
            lines.append("    %% Outbound Links (this table links TO other tables)")
            for link in outbound:
                target = sanitize(link["target_table"])
                lines.append(f"    {center_node} -->|{link['field_name']}| {target}[\"{link['target_table']}\"]")

        lines.append("```")
        return "\n".join(lines)

    def _generate_field_structure_diagram(self, table_name: str) -> str:
        """
        Generate a visual representation of table fields.

        Args:
            table_name: Name of the table

        Returns:
            Mermaid class diagram showing fields
        """
        schema = self._fetch_table_schema(table_name)
        fields = schema.get("fields", [])

        if not fields:
            return "No fields found."

        lines = ["```mermaid", "classDiagram"]

        # Sanitize table name
        safe_name = table_name.replace(" ", "_").replace("(", "").replace(")", "").replace("|", "")

        lines.append(f"    class {safe_name} {{")

        # Group fields by type
        for field in fields[:20]:  # Limit to first 20 fields for readability
            field_type = field["type"]
            field_name = field["name"].replace(" ", "_")
            lines.append(f"        +{field_type} {field_name}")

        if len(fields) > 20:
            lines.append(f"        ... and {len(fields) - 20} more fields")

        lines.append("    }")
        lines.append("```")
        return "\n".join(lines)

    def backup_views(self, table_name: str, output_dir: str) -> str:
        """
        Backup view configurations to JSON.

        Args:
            table_name: Name of the table
            output_dir: Directory to save backups

        Returns:
            Path to the backup file
        """
        schema = self._fetch_table_schema(table_name)
        views = schema.get("views", [])

        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # Sanitize filename
        safe_filename = table_name.replace("/", "_").replace("\\", "_")
        backup_file = output_path / f"{safe_filename}_views.json"

        backup_data = {
            "table_name": table_name,
            "table_id": schema.get("table_id"),
            "backup_date": datetime.now().isoformat(),
            "views": views,
        }

        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, indent=2, default=str)

        logger.info(f"View backup saved to {backup_file}")
        return str(backup_file)

    def _get_field_configuration(self, field: Dict) -> str:
        """Get field configuration details as a comma-separated string."""
        config_parts = [f"ID: {field['id']}"]

        # Add description if present
        if field.get("description"):
            config_parts.append(f"Description: {field['description']}")

        # Add type-specific details
        options = field.get("options", {})
        if options:
            if field["type"] == "multipleRecordLinks":
                target_id = options.get("linked_table_id")
                target_name = self._table_id_to_name.get(target_id, target_id)
                config_parts.append(f"Links to: {target_name}")
                if options.get('is_reversed'):
                    config_parts.append("Reversed link")
                if options.get('prefer_single'):
                    config_parts.append("Prefers single record")

            elif field["type"] in ("singleSelect", "multipleSelects"):
                choices = options.get("choices", [])
                if choices:
                    # Display ALL choices (no truncation)
                    choices_str = ", ".join(choices)
                    config_parts.append(f"Choices: {choices_str}")

            elif field["type"] == "formula":
                formula = options.get("formula", "")
                if formula:
                    if len(formula) > 100:
                        config_parts.append(f"Formula: {formula[:100]}...")
                    else:
                        config_parts.append(f"Formula: {formula}")
                    result_type = options.get('result_type', 'unknown')
                    config_parts.append(f"Result type: {result_type}")

            elif field["type"] == "rollup":
                field_id = options.get('field_id_in_linked_table', 'N/A')
                link_field_id = options.get('record_link_field_id', 'N/A')
                config_parts.append(f"Rollup field: {field_id}")
                config_parts.append(f"Link field: {link_field_id}")

            elif field["type"] in ("date", "dateTime"):
                if options.get("date_format"):
                    config_parts.append(f"Date format: {options['date_format']}")
                if options.get("time_format"):
                    config_parts.append(f"Time format: {options['time_format']}")

            elif field["type"] in ("number", "percent", "currency"):
                if options.get("precision") is not None:
                    config_parts.append(f"Precision: {options['precision']}")
                if options.get("symbol"):
                    config_parts.append(f"Symbol: {options['symbol']}")

        return ", ".join(config_parts)

    def _format_fields_table(self, fields: list) -> list:
        """Format fields as a markdown table."""
        lines = []

        # Table header
        lines.append("| Field Name | Type | Configuration |")
        lines.append("|------------|------|---------------|")

        # Table rows
        for field in fields:
            name = field['name']
            field_type = field['type']
            config = self._get_field_configuration(field)

            # Escape pipe characters in cell content
            name = name.replace("|", "\\|")
            field_type = field_type.replace("|", "\\|")
            config = config.replace("|", "\\|")

            lines.append(f"| {name} | {field_type} | {config} |")

        return lines

    def _format_view_documentation(self, view: Dict) -> str:
        """Format a view's documentation section."""
        lines = [f"### {view['name']}"]
        lines.append("")
        lines.append(f"- **Type**: `{view['type']}`")
        lines.append(f"- **View ID**: `{view['id']}`")

        if view.get("visible_field_ids"):
            field_count = len(view["visible_field_ids"]) if isinstance(view["visible_field_ids"], list) else 0
            lines.append(f"- **Visible Fields**: {field_count} fields")

        lines.append("")
        return "\n".join(lines)

    def generate_markdown_report(self, table_name: str, output_dir: str) -> str:
        """
        Generate comprehensive markdown report for a table.

        Args:
            table_name: Name of the table
            output_dir: Directory to save the report

        Returns:
            Path to the generated report
        """
        logger.info(f"Generating report for table: {table_name}")

        # Fetch schema
        schema = self._fetch_table_schema(table_name)

        # Build relationships
        relationships = self._build_link_relationships()
        outbound = relationships["outbound"].get(table_name, [])
        inbound = relationships["inbound"].get(table_name, [])

        # Start building markdown
        lines = [f"# Table: {table_name}", ""]

        # Overview section
        lines.append("## Overview")
        lines.append("")
        lines.append(f"- **Table ID**: `{schema.get('table_id', 'N/A')}`")
        lines.append(f"- **Record Count**: {schema.get('record_count', 0):,}")
        lines.append(f"- **Primary Field ID**: `{schema.get('primary_field_id', 'N/A')}`")

        if schema.get("created_time"):
            lines.append(f"- **Created**: {schema['created_time']}")

        lines.append(f"- **Last Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")

        # Fields section
        fields = schema.get("fields", [])
        lines.append(f"## Fields ({len(fields)} total)")
        lines.append("")

        if not fields:
            lines.append("No fields found.")
        else:
            # Generate fields table
            table_lines = self._format_fields_table(fields)
            lines.extend(table_lines)

        lines.append("")

        # Views section
        views = schema.get("views", [])
        lines.append(f"## Views ({len(views)} total)")
        lines.append("")

        if not views:
            lines.append("No views found or views are not accessible via API.")
        else:
            for view in views:
                lines.append(self._format_view_documentation(view))

        lines.append("")

        # Relationships section
        lines.append("## Relationships")
        lines.append("")

        lines.append(f"### Outbound Links (This table links TO other tables)")
        lines.append("")

        if not outbound:
            lines.append("No outbound links.")
        else:
            for link in outbound:
                arrow = "↔" if link["is_reversed"] else "→"
                single = " (prefer single)" if link["prefer_single"] else ""
                lines.append(f"- **{link['field_name']}** {arrow} `{link['target_table']}`{single}")

        lines.append("")

        lines.append(f"### Inbound Links (Other tables link TO this table)")
        lines.append("")

        if not inbound:
            lines.append("No inbound links.")
        else:
            for link in inbound:
                lines.append(f"- `{link['source_table']}.{link['field_name']}` → This table")

        lines.append("")

        # Dependency Diagram
        lines.append("## Dependency Diagram")
        lines.append("")
        lines.append(self._generate_relationship_diagram(table_name))
        lines.append("")

        # Field Structure Diagram
        lines.append("## Field Structure")
        lines.append("")
        lines.append(self._generate_field_structure_diagram(table_name))
        lines.append("")

        # Automations placeholder
        lines.append("## Automations")
        lines.append("")
        lines.append("> **Manual Documentation Required**")
        lines.append(">")
        lines.append("> Please document any automations that use this table:")
        lines.append("> 1. [Automation Name] - [Trigger] - [Action]")
        lines.append("> 2. ...")
        lines.append("")

        # Usage Statistics
        lines.append("## Usage Statistics")
        lines.append("")
        lines.append(f"- **Total Records**: {schema.get('record_count', 0):,}")
        lines.append(f"- **Total Fields**: {len(fields)}")
        lines.append(f"- **Total Views**: {len(views)}")
        lines.append(f"- **Outbound Links**: {len(outbound)}")
        lines.append(f"- **Inbound Links**: {len(inbound)}")
        lines.append("")

        # Notes section
        lines.append("## Notes")
        lines.append("")
        lines.append("- Add any special notes about this table here")
        lines.append("")

        # Write to file
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # Sanitize filename
        safe_filename = table_name.replace("/", "_").replace("\\", "_").replace("|", "_")
        report_file = output_path / f"{safe_filename}.md"

        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("\n".join(lines))

        logger.info(f"Report saved to {report_file}")
        return str(report_file)

    def generate_all_reports(
        self,
        output_dir: str,
        backup_views: bool = True,
        backup_dir: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Generate reports for all tables in the base.

        Args:
            output_dir: Directory to save reports
            backup_views: Whether to backup view configurations
            backup_dir: Directory for view backups (default: backups/views/)

        Returns:
            Dictionary mapping table names to report file paths
        """
        logger.info("Generating reports for all tables...")

        table_names = self.airtable.list_tables()
        logger.info(f"Found {len(table_names)} tables")

        reports = {}

        for i, table_name in enumerate(table_names, 1):
            logger.info(f"Processing {i}/{len(table_names)}: {table_name}")

            try:
                # Generate markdown report
                report_path = self.generate_markdown_report(table_name, output_dir)
                reports[table_name] = report_path

                # Backup views if requested
                if backup_views:
                    views_dir = backup_dir or "backups/views"
                    self.backup_views(table_name, views_dir)

            except Exception as e:
                logger.error(f"Error processing {table_name}: {e}")
                reports[table_name] = f"ERROR: {e}"

        logger.info(f"Generated {len(reports)} reports")
        return reports

    def generate_index(self, output_dir: str, reports: Dict[str, str]) -> str:
        """
        Generate an index file listing all tables.

        Args:
            output_dir: Directory containing reports
            reports: Dictionary mapping table names to report paths

        Returns:
            Path to index file
        """
        logger.info("Generating index file...")

        lines = ["# Airtable Base Documentation Index", ""]
        lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"Total Tables: {len(reports)}")
        lines.append("")

        lines.append("## Tables")
        lines.append("")

        # Sort tables alphabetically
        sorted_tables = sorted(reports.keys())

        for table_name in sorted_tables:
            report_path = reports[table_name]

            if report_path.startswith("ERROR"):
                lines.append(f"- **{table_name}** - {report_path}")
            else:
                # Create relative link
                filename = Path(report_path).name
                lines.append(f"- [{table_name}](./{filename})")

        lines.append("")

        # Add table list section
        lines.append("## Tables")
        lines.append("")
        lines.append("All documented tables (alphabetically):")
        lines.append("")

        # Sort table names alphabetically
        sorted_tables = sorted(reports.keys())

        for table_name in sorted_tables:
            if reports[table_name] and not reports[table_name].startswith("ERROR"):
                filename = Path(reports[table_name]).name
                lines.append(f"- [{table_name}](./{filename})")

        lines.append("")

        # Write index file
        output_path = Path(output_dir)
        index_file = output_path / "INDEX.md"

        with open(index_file, 'w', encoding='utf-8') as f:
            f.write("\n".join(lines))

        logger.info(f"Index file saved to {index_file}")
        return str(index_file)
