"""
Text to Linked Record converter for Airtable.

Converts text references in one field into linked records,
creating new records in the target table if they don't exist.
"""

from typing import Dict, Optional

from ..core import Config, AirtableClient, setup_logging
from ..core.utils import parse_multi_value

logger = setup_logging(__name__)


class TextToLinkedConverter:
    """
    Converts text field values to linked records.

    Reads text values (comma/newline separated) from a field,
    finds or creates corresponding records in a linked table,
    and updates the linked record field.

    Usage:
        converter = TextToLinkedConverter(
            source_table="Epics",
            linked_table="Tickets",
            text_field="Linked Issues",
            linked_field="Tickets",
            linked_primary_field="Key"
        )
        converter.run(dry_run=True)
    """

    def __init__(
        self,
        source_table: str,
        linked_table: str,
        text_field: str,
        linked_field: str,
        linked_primary_field: str,
        config: Optional[Config] = None
    ):
        """
        Initialize the TextToLinkedConverter.

        Args:
            source_table: Table containing the text field
            linked_table: Table to link records from
            text_field: Text field containing references
            linked_field: Linked record field to populate
            linked_primary_field: Primary field in linked table for matching
            config: Optional Config instance
        """
        self.config = config or Config.for_airtable_only()
        self.source_table = source_table
        self.linked_table = linked_table
        self.text_field = text_field
        self.linked_field = linked_field
        self.linked_primary_field = linked_primary_field

        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

        # Cache for linked record lookups
        self._linked_cache: Dict[str, str] = {}

    def load_linked_records_cache(self) -> None:
        """Load existing linked records into cache."""
        records = self.airtable.get_all_records(self.linked_table)
        self._linked_cache = {
            record["fields"].get(self.linked_primary_field): record["id"]
            for record in records
            if self.linked_primary_field in record.get("fields", {})
        }
        logger.info(f"Loaded {len(self._linked_cache)} existing linked records")

    def get_or_create_linked_record(
        self,
        name: str,
        dry_run: bool = False
    ) -> Optional[str]:
        """
        Get or create a linked record by name.

        Args:
            name: Value of the primary field
            dry_run: If True, don't actually create

        Returns:
            Record ID or None
        """
        if name in self._linked_cache:
            return self._linked_cache[name]

        if dry_run:
            logger.info(f"[DRY RUN] Would create linked record: {name}")
            return f"DRY_RUN_{name}"

        try:
            created = self.airtable.create_record(
                self.linked_table,
                {self.linked_primary_field: name}
            )
            record_id = created["id"]
            self._linked_cache[name] = record_id
            logger.info(f"Created linked record: {name}")
            return record_id
        except Exception as e:
            logger.error(f"Failed to create linked record '{name}': {e}")
            return None

    def process_record(self, record: Dict, dry_run: bool = False) -> bool:
        """
        Process a single record.

        Args:
            record: Source record to process
            dry_run: If True, only simulate

        Returns:
            True if successful, False otherwise
        """
        record_id = record["id"]
        fields = record.get("fields", {})
        raw_value = fields.get(self.text_field)

        if not raw_value:
            return False

        references = parse_multi_value(str(raw_value))
        if not references:
            return False

        # Airtable replaces the whole field, so keep the links already there
        existing_ids = fields.get(self.linked_field) or []
        linked_ids = list(existing_ids)
        for ref in references:
            linked_id = self.get_or_create_linked_record(ref, dry_run)
            if linked_id and linked_id not in linked_ids:
                linked_ids.append(linked_id)

        if linked_ids == existing_ids:
            return False

        if dry_run:
            logger.info(f"[DRY RUN] Would link record {record_id} to {len(linked_ids)} records")
            return True

        try:
            self.airtable.update_record(
                self.source_table,
                record_id,
                {self.linked_field: linked_ids}
            )
            logger.info(f"Linked record {record_id} to {len(linked_ids)} records")
            return True
        except Exception as e:
            logger.error(f"Failed to update record {record_id}: {e}")
            return False

    def run(self, dry_run: bool = False) -> Dict[str, int]:
        """
        Run the text to linked conversion.

        Args:
            dry_run: If True, only simulate

        Returns:
            Dictionary with processing statistics
        """
        logger.info("=" * 60)
        logger.info("STARTING TEXT TO LINKED CONVERSION")
        logger.info(f"Source: {self.source_table}.{self.text_field}")
        logger.info(f"Target: {self.linked_table}.{self.linked_primary_field}")
        logger.info(f"Dry run mode: {dry_run}")
        logger.info("=" * 60)

        # Load cache
        self.load_linked_records_cache()

        # Get source records
        records = self.airtable.get_all_records(self.source_table)
        logger.info(f"Processing {len(records)} source records")

        stats = {"total": len(records), "linked": 0, "skipped": 0, "created": 0}
        initial_cache_size = len(self._linked_cache)

        for record in records:
            if self.process_record(record, dry_run):
                stats["linked"] += 1
            else:
                stats["skipped"] += 1

        stats["created"] = len(self._linked_cache) - initial_cache_size

        logger.info("\n" + "=" * 60)
        logger.info("TEXT TO LINKED CONVERSION COMPLETED")
        logger.info(f"Total records: {stats['total']}")
        logger.info(f"Records linked: {stats['linked']}")
        logger.info(f"Records skipped: {stats['skipped']}")
        logger.info(f"New linked records created: {stats['created']}")
        logger.info("=" * 60)

        return stats
