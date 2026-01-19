"""
Table statistics reporter for Airtable.

Provides usage statistics for Airtable bases including
record counts, attachment counts, and storage estimates.
"""

import csv
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..core import Config, AirtableClient, setup_logging

logger = setup_logging(__name__)


class TableStats:
    """
    Generates usage statistics for Airtable bases.

    Reports on record counts, attachment counts, and estimated
    storage usage per table.

    Usage:
        stats = TableStats()
        report = stats.generate_report()
        stats.save_csv("usage_report.csv")
    """

    # Default plan limits for reference
    DEFAULT_LIMITS = {
        "records_per_base": 50000,
        "attachments_per_base_mb": 20000,  # 20 GB
    }

    def __init__(
        self,
        config: Optional[Config] = None,
        attachment_size_estimate_mb: float = 0.25
    ):
        """
        Initialize the TableStats reporter.

        Args:
            config: Optional Config instance
            attachment_size_estimate_mb: Estimated size per attachment in MB
        """
        self.config = config or Config.for_airtable_only()
        self.attachment_size_estimate = attachment_size_estimate_mb

        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

        self._report: Optional[List[Dict]] = None

    def _is_attachment_field(self, value: Any) -> bool:
        """Check if a field value contains attachments."""
        return (
            isinstance(value, list) and
            len(value) > 0 and
            isinstance(value[0], dict) and
            "url" in value[0]
        )

    def _count_attachments(self, record: Dict) -> tuple:
        """
        Count attachments in a record.

        Returns:
            Tuple of (count, estimated_size_mb)
        """
        count = 0
        fields = record.get("fields", {})

        for value in fields.values():
            if self._is_attachment_field(value):
                count += len(value)

        estimated_size = count * self.attachment_size_estimate
        return count, estimated_size

    def generate_report(self) -> List[Dict]:
        """
        Generate usage statistics for all tables in the base.

        Returns:
            List of dictionaries with table statistics
        """
        logger.info("Generating table statistics report...")

        table_names = self.airtable.list_tables()
        logger.info(f"Found {len(table_names)} tables")

        report = []
        totals = {
            "records": 0,
            "attachments": 0,
            "size_mb": 0.0
        }

        for table_name in table_names:
            logger.info(f"Processing table: {table_name}")

            records = self.airtable.get_all_records(table_name)
            record_count = len(records)
            attachment_count = 0
            attachment_size = 0.0

            for record in records:
                count, size = self._count_attachments(record)
                attachment_count += count
                attachment_size += size

            table_stats = {
                "Table": table_name,
                "Records": record_count,
                "Attachments": attachment_count,
                "Attachment Size (MB)": round(attachment_size, 2)
            }

            report.append(table_stats)

            totals["records"] += record_count
            totals["attachments"] += attachment_count
            totals["size_mb"] += attachment_size

        # Add totals row
        report.append({
            "Table": "TOTAL",
            "Records": totals["records"],
            "Attachments": totals["attachments"],
            "Attachment Size (MB)": round(totals["size_mb"], 2)
        })

        self._report = report
        logger.info(f"Report generated: {totals['records']} records, "
                   f"{totals['attachments']} attachments")

        return report

    def save_csv(self, output_path: str) -> str:
        """
        Save the report to a CSV file.

        Args:
            output_path: Path for the output CSV file

        Returns:
            Path to the saved file
        """
        if self._report is None:
            self.generate_report()

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w", newline="", encoding="utf-8") as f:
            if self._report:
                writer = csv.DictWriter(f, fieldnames=self._report[0].keys())
                writer.writeheader()
                writer.writerows(self._report)

        logger.info(f"Report saved to {path}")
        return str(path)

    def print_report(self) -> None:
        """Print the report to console."""
        if self._report is None:
            self.generate_report()

        if not self._report:
            logger.info("No data to report")
            return

        # Calculate column widths
        col_widths = {
            "Table": max(len(r["Table"]) for r in self._report),
            "Records": 10,
            "Attachments": 12,
            "Attachment Size (MB)": 20
        }

        # Print header
        header = " | ".join(
            f"{col:{col_widths[col]}}"
            for col in col_widths.keys()
        )
        print("\n" + header)
        print("-" * len(header))

        # Print rows
        for row in self._report:
            line = " | ".join(
                f"{str(row[col]):{col_widths[col]}}"
                for col in col_widths.keys()
            )
            print(line)

        # Print limits comparison
        totals = self._report[-1]
        print("\n--- Plan Limits Comparison ---")
        record_pct = (totals["Records"] / self.DEFAULT_LIMITS["records_per_base"]) * 100
        storage_pct = (totals["Attachment Size (MB)"] /
                      self.DEFAULT_LIMITS["attachments_per_base_mb"]) * 100

        print(f"Records: {totals['Records']:,} / {self.DEFAULT_LIMITS['records_per_base']:,} "
              f"({record_pct:.1f}%)")
        print(f"Storage: {totals['Attachment Size (MB)']:.2f} MB / "
              f"{self.DEFAULT_LIMITS['attachments_per_base_mb']:,} MB ({storage_pct:.1f}%)")
