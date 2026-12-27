"""
CSV to Airtable uploader with smart field mapping.

Uploads CSV data to Airtable with support for upsert operations
and type-aware field transformations.
"""

import csv
from pathlib import Path
from typing import Dict, List, Optional

from ..core import Config, AirtableClient, setup_logging
from .field_mapper import FieldMapper

logger = setup_logging(__name__)


class CSVUploader:
    """
    Uploads CSV data to Airtable with smart field mapping.

    Supports upsert operations (update if exists, create if not)
    based on a unique field.

    Usage:
        uploader = CSVUploader("Tickets", mapper=FieldMapper.for_jira_export())
        uploader.upload("export.csv", unique_field="Issue key")
    """

    def __init__(
        self,
        table_name: str,
        mapper: Optional[FieldMapper] = None,
        config: Optional[Config] = None
    ):
        """
        Initialize the CSV uploader.

        Args:
            table_name: Target Airtable table name
            mapper: FieldMapper instance for field transformations
            config: Optional Config instance
        """
        self.config = config or Config.for_airtable_only()
        self.table_name = table_name
        self.mapper = mapper or FieldMapper()

        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

    def read_csv(self, csv_path: str, encoding: str = "utf-8") -> List[Dict]:
        """
        Read and parse a CSV file.

        Args:
            csv_path: Path to the CSV file
            encoding: File encoding

        Returns:
            List of row dictionaries
        """
        path = Path(csv_path)
        if not path.exists():
            raise FileNotFoundError(f"CSV file not found: {csv_path}")

        rows = []
        with open(path, newline="", encoding=encoding) as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(dict(row))

        logger.info(f"Read {len(rows)} rows from {csv_path}")
        return rows

    def upload(
        self,
        csv_path: str,
        unique_field: Optional[str] = None,
        dry_run: bool = False,
        skip_empty_updates: bool = True
    ) -> Dict[str, int]:
        """
        Upload CSV data to Airtable.

        Args:
            csv_path: Path to the CSV file
            unique_field: Field to use for upsert (if None, always creates)
            dry_run: If True, only simulate the operation
            skip_empty_updates: If True, skip updates where no fields changed

        Returns:
            Dictionary with upload statistics
        """
        rows = self.read_csv(csv_path)
        if not rows:
            logger.warning("No rows to process")
            return {"total": 0, "created": 0, "updated": 0, "skipped": 0}

        stats = {"total": len(rows), "created": 0, "updated": 0, "skipped": 0}

        for i, row in enumerate(rows, 1):
            fields = self.mapper.map_row(row)
            if not fields:
                stats["skipped"] += 1
                continue

            unique_value = fields.get(unique_field) if unique_field else None

            if dry_run:
                action = "update" if unique_value else "create"
                logger.info(f"[DRY RUN] Would {action}: {unique_value or 'new record'}")
                stats["created" if not unique_value else "updated"] += 1
                continue

            try:
                if unique_field and unique_value:
                    # Try to find existing record
                    existing = self.airtable.find_record_by_field(
                        self.table_name, unique_field, unique_value
                    )

                    if existing:
                        # Check if update is needed
                        existing_fields = existing.get("fields", {})
                        updates_needed = {}

                        for key, value in fields.items():
                            if key not in existing_fields or not existing_fields[key]:
                                updates_needed[key] = value

                        if skip_empty_updates and not updates_needed:
                            logger.debug(f"Skipped (no changes): {unique_value}")
                            stats["skipped"] += 1
                            continue

                        self.airtable.update_record(
                            self.table_name,
                            existing["id"],
                            updates_needed if skip_empty_updates else fields
                        )
                        logger.info(f"Updated: {unique_value}")
                        stats["updated"] += 1
                        continue

                # Create new record
                self.airtable.create_record(self.table_name, fields)
                logger.info(f"Created: {unique_value or f'row {i}'}")
                stats["created"] += 1

            except Exception as e:
                logger.error(f"Error processing row {i}: {e}")
                stats["skipped"] += 1

        logger.info("=" * 50)
        logger.info("UPLOAD COMPLETED")
        logger.info(f"Total: {stats['total']}, Created: {stats['created']}, "
                   f"Updated: {stats['updated']}, Skipped: {stats['skipped']}")
        logger.info("=" * 50)

        return stats

    def upload_rows(
        self,
        rows: List[Dict],
        unique_field: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, int]:
        """
        Upload pre-parsed rows to Airtable.

        Args:
            rows: List of row dictionaries (already mapped)
            unique_field: Field to use for upsert
            dry_run: If True, only simulate the operation

        Returns:
            Dictionary with upload statistics
        """
        stats = {"total": len(rows), "created": 0, "updated": 0, "skipped": 0}

        for i, fields in enumerate(rows, 1):
            if not fields:
                stats["skipped"] += 1
                continue

            unique_value = fields.get(unique_field) if unique_field else None

            if dry_run:
                action = "update" if unique_value else "create"
                logger.info(f"[DRY RUN] Would {action}: {unique_value or 'new record'}")
                stats["created" if not unique_value else "updated"] += 1
                continue

            try:
                if unique_field and unique_value:
                    self.airtable.upsert_record(
                        self.table_name,
                        unique_field,
                        unique_value,
                        fields
                    )
                    stats["updated"] += 1
                else:
                    self.airtable.create_record(self.table_name, fields)
                    stats["created"] += 1

            except Exception as e:
                logger.error(f"Error processing row {i}: {e}")
                stats["skipped"] += 1

        return stats
