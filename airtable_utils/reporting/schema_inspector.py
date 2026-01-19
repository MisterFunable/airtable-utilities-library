"""
Table Schema Inspector for Airtable.

Generates a comprehensive report of all tables in a base,
including field mappings and linked record relationships.
"""

import csv
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from ..core import Config, AirtableClient, setup_logging

logger = setup_logging(__name__)


class SchemaInspector:
    """
    Inspects Airtable base schema and generates reports on tables and links.

    Analyzes:
    - All tables and their fields
    - Field types and configurations
    - Linked record fields and their targets
    - Relationship mapping between tables

    Usage:
        inspector = SchemaInspector()
        report = inspector.generate_report()
        inspector.save_csv("schema_report.csv")
        inspector.print_link_map()
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize the Schema Inspector.

        Args:
            config: Optional Config instance
        """
        self.config = config or Config.for_airtable_only()
        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

        self._tables_schema: Optional[List[Dict]] = None
        self._link_map: Optional[Dict[str, List[Dict]]] = None

    def _fetch_table_schema(self, table_name: str) -> Dict[str, Any]:
        """
        Fetch schema information for a table.

        Args:
            table_name: Name of the table

        Returns:
            Dictionary with table schema information
        """
        try:
            table = self.airtable.get_table(table_name)
            schema = table.schema()

            fields_info = []
            for field in schema.fields:
                field_info = {
                    "name": field.name,
                    "type": field.type,
                    "id": field.id,
                }

                # Extract additional info based on field type
                if field.type == "multipleRecordLinks":
                    # This is a linked record field
                    options = getattr(field, "options", None)
                    if options:
                        field_info["linked_table_id"] = getattr(options, "linked_table_id", None)
                        field_info["is_reversed"] = getattr(options, "is_reversed", False)
                        field_info["prefer_single"] = getattr(options, "prefers_single_record_link", False)

                elif field.type in ("singleSelect", "multipleSelects"):
                    options = getattr(field, "options", None)
                    if options:
                        choices = getattr(options, "choices", [])
                        if choices:
                            field_info["choices"] = [getattr(c, "name", str(c)) for c in choices]

                elif field.type == "multipleAttachments":
                    field_info["is_attachment"] = True

                elif field.type == "formula":
                    options = getattr(field, "options", None)
                    if options:
                        field_info["formula"] = getattr(options, "formula", None)

                elif field.type == "rollup":
                    options = getattr(field, "options", None)
                    if options:
                        field_info["rollup_field"] = getattr(options, "field_id_in_linked_table", None)

                fields_info.append(field_info)

            return {
                "table_name": table_name,
                "table_id": schema.id,
                "fields": fields_info
            }

        except Exception as e:
            logger.error(f"Error fetching schema for {table_name}: {e}")
            return {
                "table_name": table_name,
                "table_id": None,
                "fields": [],
                "error": str(e)
            }

    def _build_link_map(self) -> Dict[str, List[Dict]]:
        """
        Build a map of linked record relationships.

        Returns:
            Dictionary mapping table names to their linked relationships
        """
        link_map = defaultdict(list)
        table_id_to_name = {}

        # First pass: build table ID to name mapping
        for table_schema in self._tables_schema:
            if table_schema.get("table_id"):
                table_id_to_name[table_schema["table_id"]] = table_schema["table_name"]

        # Second pass: map relationships
        for table_schema in self._tables_schema:
            table_name = table_schema["table_name"]

            for field in table_schema["fields"]:
                if field["type"] == "multipleRecordLinks":
                    linked_table_id = field.get("linked_table_id")
                    linked_table_name = table_id_to_name.get(linked_table_id, "Unknown")

                    link_map[table_name].append({
                        "field_name": field["name"],
                        "field_id": field["id"],
                        "target_table": linked_table_name,
                        "target_table_id": linked_table_id,
                        "is_reversed": field.get("is_reversed", False),
                        "prefer_single": field.get("prefer_single", False)
                    })

        return dict(link_map)

    def generate_report(self) -> List[Dict]:
        """
        Generate comprehensive schema report for all tables.

        Returns:
            List of table schema dictionaries
        """
        logger.info("Generating schema report...")

        table_names = self.airtable.list_tables()
        logger.info(f"Found {len(table_names)} tables")

        self._tables_schema = []
        for table_name in table_names:
            logger.info(f"Inspecting table: {table_name}")
            schema = self._fetch_table_schema(table_name)
            self._tables_schema.append(schema)

        # Build link map
        self._link_map = self._build_link_map()

        logger.info("Schema report generated")
        return self._tables_schema

    def save_csv(self, output_path: str) -> str:
        """
        Save the schema report to CSV files.

        Creates two CSV files:
        1. {output_path}_fields.csv - All fields by table
        2. {output_path}_links.csv - Linked record relationships

        Args:
            output_path: Base path for output files

        Returns:
            Path to the main output file
        """
        if self._tables_schema is None:
            self.generate_report()

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        # Save fields report
        fields_path = path.parent / f"{path.stem}_fields.csv"
        with open(fields_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Table", "Field Name", "Field Type", "Field ID", "Additional Info"])

            for table in self._tables_schema:
                table_name = table["table_name"]
                for field in table["fields"]:
                    additional_info = ""
                    if field["type"] == "multipleRecordLinks":
                        additional_info = f"Links to: {field.get('linked_table_id', 'Unknown')}"
                    elif "choices" in field:
                        additional_info = f"Choices: {', '.join(field['choices'][:3])}..."
                    elif "formula" in field:
                        additional_info = f"Formula: {field['formula']}"

                    writer.writerow([
                        table_name,
                        field["name"],
                        field["type"],
                        field["id"],
                        additional_info
                    ])

        logger.info(f"Fields report saved to {fields_path}")

        # Save links report
        links_path = path.parent / f"{path.stem}_links.csv"
        with open(links_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Source Table",
                "Link Field Name",
                "Target Table",
                "Is Reversed",
                "Prefer Single"
            ])

            for table_name, links in self._link_map.items():
                for link in links:
                    writer.writerow([
                        table_name,
                        link["field_name"],
                        link["target_table"],
                        "Yes" if link["is_reversed"] else "No",
                        "Yes" if link["prefer_single"] else "No"
                    ])

        logger.info(f"Links report saved to {links_path}")

        return str(fields_path)

    def print_link_map(self) -> None:
        """Print a visual representation of table relationships."""
        if self._link_map is None:
            self.generate_report()

        print("\n" + "=" * 80)
        print("TABLE LINK RELATIONSHIPS")
        print("=" * 80)

        for table_name, links in sorted(self._link_map.items()):
            if links:
                print(f"\n{table_name}:")
                for link in links:
                    arrow = "←" if link["is_reversed"] else "→"
                    single = " (single)" if link["prefer_single"] else ""
                    print(f"  {arrow} {link['field_name']}{single} → {link['target_table']}")

    def get_field_type_summary(self) -> Dict[str, int]:
        """
        Get a summary of field types across all tables.

        Returns:
            Dictionary mapping field type to count
        """
        if self._tables_schema is None:
            self.generate_report()

        type_counts = defaultdict(int)
        for table in self._tables_schema:
            for field in table["fields"]:
                type_counts[field["type"]] += 1

        return dict(type_counts)

    def find_tables_without_links(self) -> List[str]:
        """
        Find tables that don't have any linked record fields.

        Returns:
            List of table names without links
        """
        if self._link_map is None:
            self.generate_report()

        all_tables = {t["table_name"] for t in self._tables_schema}
        tables_with_links = set(self._link_map.keys())

        # Also find tables that are linked TO but don't link from
        linked_to = set()
        for links in self._link_map.values():
            for link in links:
                linked_to.add(link["target_table"])

        return sorted(all_tables - tables_with_links)

    def get_link_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about linked record fields.

        Returns:
            Dictionary with link statistics
        """
        if self._link_map is None:
            self.generate_report()

        total_link_fields = sum(len(links) for links in self._link_map.values())
        tables_with_links = len(self._link_map)
        total_tables = len(self._tables_schema)

        # Find bidirectional links
        bidirectional_count = 0
        for table_name, links in self._link_map.items():
            for link in links:
                if link["is_reversed"]:
                    bidirectional_count += 1

        return {
            "total_tables": total_tables,
            "tables_with_links": tables_with_links,
            "tables_without_links": total_tables - tables_with_links,
            "total_link_fields": total_link_fields,
            "bidirectional_links": bidirectional_count,
            "unidirectional_links": total_link_fields - bidirectional_count
        }
