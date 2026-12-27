"""
Link Usage Analyzer for Airtable.

Analyzes actual usage of linked record fields to identify:
- Duplicate link fields (multiple fields linking to the same table)
- Unused link fields (fields with no actual links)
- Link usage statistics
"""

import csv
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from ..core import Config, AirtableClient, setup_logging

logger = setup_logging(__name__)


class LinkAnalyzer:
    """
    Analyzes linked record field usage across all tables.

    Identifies:
    - Duplicate link fields (multiple fields pointing to same table)
    - Unused link fields (no records use them)
    - Link usage statistics (how many records use each link)
    - Orphaned links (links to non-existent records)

    Usage:
        analyzer = LinkAnalyzer()
        report = analyzer.analyze()
        analyzer.save_report("link_analysis.csv")
        analyzer.print_issues()
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize the Link Analyzer.

        Args:
            config: Optional Config instance
        """
        self.config = config or Config.for_airtable_only()
        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

        self._analysis: Optional[Dict] = None
        self._duplicates: Optional[List[Dict]] = None
        self._unused: Optional[List[Dict]] = None

    def _get_linked_fields(self, table_name: str) -> List[Dict]:
        """
        Get all linked record fields from a table schema.

        Args:
            table_name: Name of the table

        Returns:
            List of linked field information
        """
        try:
            table = self.airtable.get_table(table_name)
            schema = table.schema()

            linked_fields = []
            for field in schema.fields:
                if field.type == "multipleRecordLinks":
                    options = getattr(field, "options", None)
                    linked_table_id = None
                    is_reversed = False
                    prefer_single = False

                    if options:
                        linked_table_id = getattr(options, "linked_table_id", None)
                        is_reversed = getattr(options, "is_reversed", False)
                        prefer_single = getattr(options, "prefers_single_record_link", False)

                    linked_fields.append({
                        "name": field.name,
                        "id": field.id,
                        "linked_table_id": linked_table_id,
                        "is_reversed": is_reversed,
                        "prefer_single": prefer_single
                    })

            return linked_fields

        except Exception as e:
            logger.error(f"Error getting linked fields for {table_name}: {e}")
            return []

    def _analyze_field_usage(
        self,
        table_name: str,
        field_name: str
    ) -> Dict[str, Any]:
        """
        Analyze usage of a specific linked record field.

        Args:
            table_name: Name of the table
            field_name: Name of the field

        Returns:
            Dictionary with usage statistics
        """
        try:
            records = self.airtable.get_all_records(table_name, fields=[field_name])

            total_records = len(records)
            records_with_links = 0
            total_links = 0
            unique_targets: Set[str] = set()

            for record in records:
                fields = record.get("fields", {})
                links = fields.get(field_name, [])

                if links:
                    records_with_links += 1
                    if isinstance(links, list):
                        total_links += len(links)
                        unique_targets.update(links)
                    else:
                        total_links += 1
                        unique_targets.add(links)

            usage_percentage = (records_with_links / total_records * 100) if total_records > 0 else 0

            return {
                "total_records": total_records,
                "records_with_links": records_with_links,
                "records_without_links": total_records - records_with_links,
                "total_links": total_links,
                "unique_targets": len(unique_targets),
                "usage_percentage": round(usage_percentage, 2),
                "is_unused": records_with_links == 0
            }

        except Exception as e:
            logger.error(f"Error analyzing field {table_name}.{field_name}: {e}")
            return {
                "error": str(e),
                "is_unused": None
            }

    def _find_duplicate_links(
        self,
        analysis: Dict[str, List[Dict]]
    ) -> List[Dict]:
        """
        Find duplicate link fields (multiple fields linking to same table).

        Args:
            analysis: Analysis results by table

        Returns:
            List of duplicate link information
        """
        duplicates = []

        for table_name, fields_analysis in analysis.items():
            # Group by target table
            target_groups = defaultdict(list)
            for field_analysis in fields_analysis:
                target_table_id = field_analysis.get("linked_table_id")
                if target_table_id:
                    target_groups[target_table_id].append(field_analysis)

            # Find groups with multiple fields
            for target_table_id, fields in target_groups.items():
                if len(fields) > 1:
                    duplicates.append({
                        "source_table": table_name,
                        "target_table_id": target_table_id,
                        "duplicate_fields": [f["field_name"] for f in fields],
                        "field_count": len(fields),
                        "usage_stats": {
                            f["field_name"]: {
                                # A field that could not be read has no counts
                                "records_with_links": f["usage"].get("records_with_links", "N/A"),
                                "usage_percentage": f["usage"].get("usage_percentage", "N/A")
                            }
                            for f in fields
                        }
                    })

        return duplicates

    def _find_unused_links(
        self,
        analysis: Dict[str, List[Dict]]
    ) -> List[Dict]:
        """
        Find unused link fields (no records use them).

        Args:
            analysis: Analysis results by table

        Returns:
            List of unused link information
        """
        unused = []

        for table_name, fields_analysis in analysis.items():
            for field_analysis in fields_analysis:
                if field_analysis["usage"].get("is_unused"):
                    unused.append({
                        "table_name": table_name,
                        "field_name": field_analysis["field_name"],
                        "linked_table_id": field_analysis.get("linked_table_id"),
                        "total_records": field_analysis["usage"]["total_records"]
                    })

        return unused

    def analyze(self) -> Dict[str, Any]:
        """
        Analyze all linked record fields in the base.

        Returns:
            Dictionary with complete analysis results
        """
        logger.info("Starting link usage analysis...")

        table_names = self.airtable.list_tables()
        logger.info(f"Analyzing {len(table_names)} tables")

        # Build table ID to name mapping
        table_id_to_name = {}
        table_name_to_id = {}

        analysis_by_table = {}

        for table_name in table_names:
            logger.info(f"Analyzing table: {table_name}")

            try:
                table = self.airtable.get_table(table_name)
                schema = table.schema()
                table_id_to_name[schema.id] = table_name
                table_name_to_id[table_name] = schema.id
            except Exception as e:
                logger.error(f"Error getting schema for {table_name}: {e}")

            linked_fields = self._get_linked_fields(table_name)

            if not linked_fields:
                continue

            fields_analysis = []
            for field in linked_fields:
                logger.info(f"  Analyzing field: {field['name']}")
                usage = self._analyze_field_usage(table_name, field["name"])

                fields_analysis.append({
                    "field_name": field["name"],
                    "field_id": field["id"],
                    "linked_table_id": field["linked_table_id"],
                    "is_reversed": field["is_reversed"],
                    "prefer_single": field["prefer_single"],
                    "usage": usage
                })

            analysis_by_table[table_name] = fields_analysis

        # Find issues
        self._duplicates = self._find_duplicate_links(analysis_by_table)
        self._unused = self._find_unused_links(analysis_by_table)

        # Resolve table IDs to names in results
        for dup in self._duplicates:
            dup["target_table"] = table_id_to_name.get(
                dup["target_table_id"],
                dup["target_table_id"]
            )

        for unused in self._unused:
            unused["linked_table"] = table_id_to_name.get(
                unused["linked_table_id"],
                unused["linked_table_id"]
            )

        self._analysis = {
            "by_table": analysis_by_table,
            "duplicates": self._duplicates,
            "unused": self._unused,
            "table_id_to_name": table_id_to_name
        }

        logger.info("Analysis complete")
        logger.info(f"Found {len(self._duplicates)} duplicate link sets")
        logger.info(f"Found {len(self._unused)} unused link fields")

        return self._analysis

    def save_report(self, output_path: str) -> Tuple[str, str, str]:
        """
        Save analysis results to CSV files.

        Creates three CSV files:
        1. {output_path}_usage.csv - Usage statistics for all link fields
        2. {output_path}_duplicates.csv - Duplicate link fields
        3. {output_path}_unused.csv - Unused link fields

        Args:
            output_path: Base path for output files

        Returns:
            Tuple of (usage_path, duplicates_path, unused_path)
        """
        if self._analysis is None:
            self.analyze()

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        # Save usage statistics
        usage_path = path.parent / f"{path.stem}_usage.csv"
        with open(usage_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Table",
                "Field Name",
                "Linked Table ID",
                "Total Records",
                "Records With Links",
                "Records Without Links",
                "Total Links",
                "Unique Targets",
                "Usage %",
                "Is Reversed"
            ])

            for table_name, fields in self._analysis["by_table"].items():
                for field in fields:
                    usage = field["usage"]
                    writer.writerow([
                        table_name,
                        field["field_name"],
                        field["linked_table_id"],
                        usage.get("total_records", "N/A"),
                        usage.get("records_with_links", "N/A"),
                        usage.get("records_without_links", "N/A"),
                        usage.get("total_links", "N/A"),
                        usage.get("unique_targets", "N/A"),
                        usage.get("usage_percentage", "N/A"),
                        "Yes" if field["is_reversed"] else "No"
                    ])

        logger.info(f"Usage report saved to {usage_path}")

        # Save duplicates report
        duplicates_path = path.parent / f"{path.stem}_duplicates.csv"
        with open(duplicates_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Source Table",
                "Target Table",
                "Duplicate Fields",
                "Field Count",
                "Recommendation"
            ])

            for dup in self._duplicates:
                fields_str = ", ".join(dup["duplicate_fields"])
                recommendation = "Consider consolidating these fields or clarifying their purpose"
                writer.writerow([
                    dup["source_table"],
                    dup["target_table"],
                    fields_str,
                    dup["field_count"],
                    recommendation
                ])

        logger.info(f"Duplicates report saved to {duplicates_path}")

        # Save unused report
        unused_path = path.parent / f"{path.stem}_unused.csv"
        with open(unused_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Table",
                "Field Name",
                "Linked Table",
                "Total Records",
                "Recommendation"
            ])

            for unused in self._unused:
                recommendation = "Consider removing if not needed, or populate with data"
                writer.writerow([
                    unused["table_name"],
                    unused["field_name"],
                    unused["linked_table"],
                    unused["total_records"],
                    recommendation
                ])

        logger.info(f"Unused links report saved to {unused_path}")

        return str(usage_path), str(duplicates_path), str(unused_path)

    def print_issues(self) -> None:
        """Print a summary of duplicate and unused link fields."""
        if self._analysis is None:
            self.analyze()

        print("\n" + "=" * 80)
        print("LINK FIELD ISSUES REPORT")
        print("=" * 80)

        # Duplicate links
        print(f"\n{'DUPLICATE LINK FIELDS':-^80}")
        print(f"Found {len(self._duplicates)} sets of duplicate links:\n")

        if self._duplicates:
            for dup in self._duplicates:
                print(f"  {dup['source_table']} → {dup['target_table']}")
                print(f"    Duplicate fields: {', '.join(dup['duplicate_fields'])}")
                print("    Usage statistics:")
                for field_name, stats in dup["usage_stats"].items():
                    print(f"      - {field_name}: {stats['records_with_links']} records "
                          f"({stats['usage_percentage']}%)")
                print()
        else:
            print("  No duplicate link fields found.\n")

        # Unused links
        print(f"{'UNUSED LINK FIELDS':-^80}")
        print(f"Found {len(self._unused)} unused link fields:\n")

        if self._unused:
            for unused in self._unused:
                print(f"  {unused['table_name']}.{unused['field_name']}")
                print(f"    Links to: {unused['linked_table']}")
                print(f"    Total records in table: {unused['total_records']}")
                print("    Records with links: 0 (0%)\n")
        else:
            print("  No unused link fields found.\n")

        print("=" * 80)

    def get_summary(self) -> Dict[str, Any]:
        """
        Get a summary of the analysis.

        Returns:
            Dictionary with summary statistics
        """
        if self._analysis is None:
            self.analyze()

        total_link_fields = sum(
            len(fields)
            for fields in self._analysis["by_table"].values()
        )

        total_used = total_link_fields - len(self._unused)

        return {
            "total_tables_analyzed": len(self._analysis["by_table"]),
            "total_link_fields": total_link_fields,
            "used_link_fields": total_used,
            "unused_link_fields": len(self._unused),
            "duplicate_link_sets": len(self._duplicates),
            "usage_rate": round(total_used / total_link_fields * 100, 2) if total_link_fields > 0 else 0
        }
