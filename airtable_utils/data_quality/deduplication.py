"""
Deduplication utility for Airtable records.

Finds and consolidates duplicate records based on a unique field,
updating linked records to point to the canonical record.
"""

from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple

from ..core import Config, AirtableClient, setup_logging

logger = setup_logging(__name__)


class Deduplicator:
    """
    Finds and consolidates duplicate records in Airtable.

    Identifies duplicates based on a unique field, updates linked records
    to point to the canonical record, and optionally deletes duplicates.

    Usage:
        dedup = Deduplicator("Engineers", unique_field="Email")
        dedup.add_linked_table("Projects", "Engineer")
        dedup.add_linked_table("Tasks", "Engineer")
        dedup.run(dry_run=True)
    """

    def __init__(
        self,
        table_name: str,
        unique_field: str,
        config: Optional[Config] = None
    ):
        """
        Initialize the Deduplicator.

        Args:
            table_name: Table to deduplicate
            unique_field: Field to use for identifying duplicates
            config: Optional Config instance
        """
        self.config = config or Config.for_airtable_only()
        self.table_name = table_name
        self.unique_field = unique_field
        self.linked_tables: List[Tuple[str, str]] = []
        self._still_linked: Set[str] = set()

        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

    def add_linked_table(self, table_name: str, link_field: str) -> "Deduplicator":
        """
        Add a linked table to update when consolidating duplicates.

        Args:
            table_name: Name of the table with links to update
            link_field: Name of the linked record field

        Returns:
            Self for method chaining
        """
        self.linked_tables.append((table_name, link_field))
        return self

    def find_duplicates(self) -> Dict[str, List[str]]:
        """
        Find all duplicate records based on the unique field.

        Returns:
            Dictionary mapping unique values to lists of record IDs
        """
        logger.info(f"Finding duplicates by {self.unique_field}...")
        records = self.airtable.get_all_records(self.table_name)

        key_to_ids = defaultdict(list)
        for record in records:
            fields = record.get("fields", {})
            key = fields.get(self.unique_field)
            if key:
                key_to_ids[str(key).strip()].append(record["id"])

        duplicates = {k: v for k, v in key_to_ids.items() if len(v) > 1}
        logger.info(f"Found {len(duplicates)} duplicate groups")

        return duplicates

    def update_linked_records(
        self,
        canonical_id: str,
        duplicate_ids: List[str],
        dry_run: bool = False
    ) -> int:
        """
        Update linked records to point to the canonical record.

        Args:
            canonical_id: Record ID to keep
            duplicate_ids: Record IDs being removed
            dry_run: If True, only simulate

        Returns:
            Number of records updated
        """
        updates_count = 0

        for table_name, link_field in self.linked_tables:
            records = self.airtable.get_all_records(table_name)

            for record in records:
                record_id = record["id"]
                fields = record.get("fields", {})
                linked = fields.get(link_field)

                if not linked or not isinstance(linked, list):
                    continue

                new_linked_ids = []
                needs_update = False

                for link_id in linked:
                    if link_id in duplicate_ids:
                        link_id = canonical_id
                        needs_update = True
                    if link_id not in new_linked_ids:
                        new_linked_ids.append(link_id)

                if needs_update:
                    if dry_run:
                        logger.info(f"[DRY RUN] Would update {table_name} record {record_id}")
                    else:
                        try:
                            self.airtable.update_record(
                                table_name,
                                record_id,
                                {link_field: new_linked_ids}
                            )
                            logger.info(f"Updated {table_name} record {record_id}")
                        except Exception as e:
                            logger.error(f"Failed to update {table_name} record {record_id}: {e}")
                            # The link still points at a duplicate, so that
                            # duplicate must not be deleted
                            self._still_linked.update(
                                i for i in linked if i in duplicate_ids
                            )
                            continue
                    updates_count += 1

        return updates_count

    def delete_duplicates(
        self,
        duplicate_ids: List[str],
        dry_run: bool = False
    ) -> int:
        """
        Delete duplicate records.

        Args:
            duplicate_ids: Record IDs to delete
            dry_run: If True, only simulate

        Returns:
            Number of records deleted
        """
        deleted_count = 0

        for dup_id in duplicate_ids:
            if dup_id in self._still_linked:
                logger.warning(f"Keeping {dup_id}: a link to it could not be updated")
                continue
            if dry_run:
                logger.info(f"[DRY RUN] Would delete record {dup_id}")
            else:
                try:
                    self.airtable.delete_record(self.table_name, dup_id)
                    logger.info(f"Deleted record {dup_id}")
                except Exception as e:
                    logger.error(f"Failed to delete {dup_id}: {e}")
                    continue
            deleted_count += 1

        return deleted_count

    def run(
        self,
        dry_run: bool = True,
        delete_duplicates: bool = True
    ) -> Dict[str, int]:
        """
        Run the deduplication process.

        Args:
            dry_run: If True, only simulate (recommended first!)
            delete_duplicates: If True, delete duplicate records after updating links

        Returns:
            Dictionary with processing statistics
        """
        logger.info("=" * 60)
        logger.info("STARTING DEDUPLICATION")
        logger.info(f"Table: {self.table_name}, Unique field: {self.unique_field}")
        logger.info(f"Dry run mode: {dry_run}")
        logger.info("=" * 60)

        duplicates = self.find_duplicates()

        if not duplicates:
            logger.info("No duplicates found")
            return {"duplicate_groups": 0, "links_updated": 0, "records_deleted": 0}

        stats = {
            "duplicate_groups": len(duplicates),
            "links_updated": 0,
            "records_deleted": 0
        }

        for key, ids in duplicates.items():
            canonical_id = ids[0]
            duplicate_ids = ids[1:]

            logger.info(f"\nProcessing '{key}' - keeping {canonical_id}, "
                       f"removing {len(duplicate_ids)} duplicates")

            # Update linked records
            stats["links_updated"] += self.update_linked_records(
                canonical_id, duplicate_ids, dry_run
            )

            # Delete duplicates if requested
            if delete_duplicates:
                stats["records_deleted"] += self.delete_duplicates(
                    duplicate_ids, dry_run
                )

        logger.info("\n" + "=" * 60)
        logger.info("DEDUPLICATION COMPLETED")
        logger.info(f"Duplicate groups: {stats['duplicate_groups']}")
        logger.info(f"Links updated: {stats['links_updated']}")
        logger.info(f"Records deleted: {stats['records_deleted']}")
        if dry_run:
            logger.info("Run with dry_run=False to apply changes")
        logger.info("=" * 60)

        return stats
