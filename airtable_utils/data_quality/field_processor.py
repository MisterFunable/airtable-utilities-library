"""
Field processor for Airtable automations.

Processes field values and populates derived fields,
such as converting text to multi-select.
"""

from typing import Any, Callable, Dict, List, Optional

from ..core import Config, AirtableClient, setup_logging
from ..core.utils import parse_multi_value

logger = setup_logging(__name__)


class FieldProcessor:
    """
    Processes and transforms field values in Airtable records.

    Reads source field values, applies transformations, and
    populates target fields.

    Usage:
        processor = FieldProcessor("Tickets")
        processor.add_text_to_multiselect("WF Assignments", "WF Assignments (Auto)")
        processor.run(dry_run=True)
    """

    def __init__(
        self,
        table_name: str,
        config: Optional[Config] = None
    ):
        """
        Initialize the FieldProcessor.

        Args:
            table_name: Table to process
            config: Optional Config instance
        """
        self.config = config or Config.for_airtable_only()
        self.table_name = table_name

        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

        # List of (source_field, target_field, transform_fn)
        self._processors: List[tuple] = []

    def add_processor(
        self,
        source_field: str,
        target_field: str,
        transform: Callable[[Any], Any]
    ) -> "FieldProcessor":
        """
        Add a field processor.

        Args:
            source_field: Field to read from
            target_field: Field to write to
            transform: Transformation function

        Returns:
            Self for method chaining
        """
        self._processors.append((source_field, target_field, transform))
        return self

    def add_text_to_multiselect(
        self,
        source_field: str,
        target_field: str
    ) -> "FieldProcessor":
        """
        Add a text to multi-select processor.

        Converts comma/newline separated text to multi-select values.

        Args:
            source_field: Text field to read from
            target_field: Multi-select field to write to

        Returns:
            Self for method chaining
        """
        def transform(value: Any) -> List[str]:
            if not value:
                return []
            # Clean up the value
            cleaned = str(value).replace('\n', ',').replace('\r', '').replace('\t', ' ')
            return parse_multi_value(cleaned)

        return self.add_processor(source_field, target_field, transform)

    def add_copy(
        self,
        source_field: str,
        target_field: str
    ) -> "FieldProcessor":
        """
        Add a simple copy processor.

        Args:
            source_field: Field to copy from
            target_field: Field to copy to

        Returns:
            Self for method chaining
        """
        return self.add_processor(source_field, target_field, lambda x: x)

    def process_record(
        self,
        record: Dict,
        dry_run: bool = False,
        skip_existing: bool = True
    ) -> bool:
        """
        Process a single record.

        Args:
            record: Record to process
            dry_run: If True, only simulate
            skip_existing: If True, skip records where target field is already set

        Returns:
            True if updated, False if skipped
        """
        record_id = record["id"]
        fields = record.get("fields", {})
        updates = {}

        for source_field, target_field, transform in self._processors:
            # Skip if target already has value
            if skip_existing and target_field in fields and fields[target_field]:
                continue

            source_value = fields.get(source_field)
            if not source_value:
                continue

            try:
                transformed = transform(source_value)
                if transformed:
                    updates[target_field] = transformed
            except Exception as e:
                logger.error(f"Error transforming {source_field} in record {record_id}: {e}")

        if not updates:
            return False

        if dry_run:
            logger.info(f"[DRY RUN] Would update record {record_id}: {list(updates.keys())}")
            return True

        try:
            self.airtable.update_record(self.table_name, record_id, updates)
            logger.info(f"Updated record {record_id}: {list(updates.keys())}")
            return True
        except Exception as e:
            logger.error(f"Failed to update record {record_id}: {e}")
            return False

    def run(
        self,
        dry_run: bool = False,
        skip_existing: bool = True
    ) -> Dict[str, int]:
        """
        Run the field processing.

        Args:
            dry_run: If True, only simulate
            skip_existing: If True, skip records where target field is set

        Returns:
            Dictionary with processing statistics
        """
        logger.info("=" * 60)
        logger.info("STARTING FIELD PROCESSING")
        logger.info(f"Table: {self.table_name}")
        logger.info(f"Processors: {len(self._processors)}")
        logger.info(f"Dry run mode: {dry_run}")
        logger.info("=" * 60)

        records = self.airtable.get_all_records(self.table_name)
        logger.info(f"Processing {len(records)} records")

        stats = {"total": len(records), "updated": 0, "skipped": 0}

        for record in records:
            if self.process_record(record, dry_run, skip_existing):
                stats["updated"] += 1
            else:
                stats["skipped"] += 1

        logger.info("\n" + "=" * 60)
        logger.info("FIELD PROCESSING COMPLETED")
        logger.info(f"Total records: {stats['total']}")
        logger.info(f"Updated: {stats['updated']}")
        logger.info(f"Skipped: {stats['skipped']}")
        logger.info("=" * 60)

        return stats
