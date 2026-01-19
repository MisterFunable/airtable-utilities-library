"""
Bi-directional link maintenance for Airtable.

Ensures that self-linking linked record fields maintain
bidirectional relationships (if A links to B, B links to A).
"""

from typing import Dict, List, Optional, Set

from ..core import Config, AirtableClient, setup_logging

logger = setup_logging(__name__)


class BidirectionalLinker:
    """
    Ensures bidirectional linking in self-linking record fields.

    When record A links to record B, this utility ensures B also
    links back to A.

    Usage:
        linker = BidirectionalLinker("Tickets", "Related Tickets")
        linker.run(dry_run=True)
    """

    def __init__(
        self,
        table_name: str,
        link_field: str,
        config: Optional[Config] = None
    ):
        """
        Initialize the BidirectionalLinker.

        Args:
            table_name: Table with self-linking field
            link_field: Name of the linked record field
            config: Optional Config instance
        """
        self.config = config or Config.for_airtable_only()
        self.table_name = table_name
        self.link_field = link_field

        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

    def build_link_map(self, records: List[Dict]) -> Dict[str, Set[str]]:
        """
        Build a map of record IDs to their linked record IDs.

        Args:
            records: List of Airtable records

        Returns:
            Dictionary mapping record ID to set of linked IDs
        """
        link_map = {}
        for record in records:
            record_id = record["id"]
            related_ids = record.get("fields", {}).get(self.link_field, [])
            link_map[record_id] = set(related_ids)
        return link_map

    def ensure_bidirectional(
        self,
        link_map: Dict[str, Set[str]]
    ) -> Dict[str, Set[str]]:
        """
        Ensure all links are bidirectional.

        Args:
            link_map: Current link map

        Returns:
            Updated link map with bidirectional links
        """
        for record_id, related_ids in list(link_map.items()):
            for related_id in related_ids:
                if related_id not in link_map:
                    continue
                if record_id not in link_map[related_id]:
                    link_map[related_id].add(record_id)
        return link_map

    def find_updates_needed(
        self,
        records: List[Dict],
        new_link_map: Dict[str, Set[str]]
    ) -> List[tuple]:
        """
        Find records that need to be updated.

        Args:
            records: Original records
            new_link_map: Updated link map

        Returns:
            List of (record_id, new_links) tuples
        """
        updates = []
        for record in records:
            record_id = record["id"]
            original_ids = set(record.get("fields", {}).get(self.link_field, []))
            new_ids = new_link_map.get(record_id, set())

            if new_ids != original_ids:
                updates.append((record_id, list(new_ids)))

        return updates

    def run(self, dry_run: bool = False) -> Dict[str, int]:
        """
        Run the bidirectional linking process.

        Args:
            dry_run: If True, only simulate the operation

        Returns:
            Dictionary with processing statistics
        """
        logger.info("=" * 60)
        logger.info("STARTING BIDIRECTIONAL LINK MAINTENANCE")
        logger.info(f"Table: {self.table_name}, Field: {self.link_field}")
        logger.info(f"Dry run mode: {dry_run}")
        logger.info("=" * 60)

        # Load all records
        records = self.airtable.get_all_records(self.table_name)
        logger.info(f"Loaded {len(records)} records")

        # Build link map and ensure bidirectional
        link_map = self.build_link_map(records)
        new_link_map = self.ensure_bidirectional(link_map)

        # Find updates needed
        updates = self.find_updates_needed(records, new_link_map)
        logger.info(f"Found {len(updates)} records needing updates")

        stats = {"total_records": len(records), "updated": 0, "failed": 0}

        # Apply updates
        for record_id, new_links in updates:
            if dry_run:
                logger.info(f"[DRY RUN] Would update record {record_id}")
                stats["updated"] += 1
            else:
                try:
                    self.airtable.update_record(
                        self.table_name,
                        record_id,
                        {self.link_field: new_links}
                    )
                    logger.info(f"Updated record {record_id}")
                    stats["updated"] += 1
                except Exception as e:
                    logger.error(f"Failed to update record {record_id}: {e}")
                    stats["failed"] += 1

        logger.info("\n" + "=" * 60)
        logger.info("BIDIRECTIONAL LINKING COMPLETED")
        logger.info(f"Records processed: {stats['total_records']}")
        logger.info(f"Records updated: {stats['updated']}")
        logger.info(f"Failed: {stats['failed']}")
        logger.info("=" * 60)

        return stats
