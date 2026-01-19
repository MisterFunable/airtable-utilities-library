"""
Migration Plan Generator.

Generates detailed MIGRATION_PLAN.md for consolidating or migrating tables.
"""

import csv
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set

from ..core import Config, AirtableClient, setup_logging

logger = setup_logging(__name__)


class MigrationPlanGenerator:
    """
    Generates MIGRATION_PLAN.md for table consolidation or migration.

    Creates comprehensive migration plans including:
    - Field mapping
    - Data migration strategy
    - Automation migration steps
    - Validation procedures
    - Rollback plan
    - Timeline

    Usage:
        generator = MigrationPlanGenerator(
            source_table="Source Table",
            target_table="Target Table"
        )
        generator.analyze()
        generator.generate_plan("reports/SOURCE_TABLE_MIGRATION_PLAN.md")
    """

    def __init__(
        self,
        source_table: str,
        target_table: str,
        config: Optional[Config] = None
    ):
        """
        Initialize the Migration Plan Generator.

        Args:
            source_table: Table to migrate from
            target_table: Table to migrate to
            config: Optional Config instance
        """
        self.source_table = source_table
        self.target_table = target_table
        self.config = config or Config.for_airtable_only()

        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

        self.source_fields = []
        self.target_fields = []
        self.source_count = 0
        self.target_count = 0
        self.common_fields = []
        self.missing_fields = []

    def analyze(self) -> None:
        """Analyze source and target tables."""
        logger.info(f"Analyzing migration from {self.source_table} to {self.target_table}...")

        # Get table schemas
        source_schema = self.airtable.get_table_schema(self.source_table)
        target_schema = self.airtable.get_table_schema(self.target_table)

        self.source_fields = source_schema.get('fields', [])
        self.target_fields = target_schema.get('fields', [])

        # Get record counts
        source_records = self.airtable.get_all_records(self.source_table, max_records=1)
        target_records = self.airtable.get_all_records(self.target_table, max_records=1)

        # Note: This is approximate. For exact count, would need to fetch all records
        self.source_count = len(self.airtable.get_all_records(self.source_table))
        self.target_count = len(self.airtable.get_all_records(self.target_table))

        # Find common and missing fields
        source_field_names = {f['name'] for f in self.source_fields}
        target_field_names = {f['name'] for f in self.target_fields}

        self.common_fields = list(source_field_names & target_field_names)
        self.missing_fields = list(source_field_names - target_field_names)

        logger.info(f"Source: {len(self.source_fields)} fields, {self.source_count:,} records")
        logger.info(f"Target: {len(self.target_fields)} fields, {self.target_count:,} records")
        logger.info(f"Common fields: {len(self.common_fields)}")
        logger.info(f"Missing fields: {len(self.missing_fields)}")

    def generate_plan(self, output_path: str) -> str:
        """
        Generate MIGRATION_PLAN.md file.

        Args:
            output_path: Path for output file

        Returns:
            Path to generated file
        """
        logger.info("Generating migration plan...")

        lines = []
        lines.extend(self._generate_header())
        lines.extend(self._generate_executive_summary())
        lines.extend(self._generate_field_migration())
        lines.extend(self._generate_data_migration())
        lines.extend(self._generate_automation_migration())
        lines.extend(self._generate_cutover_plan())
        lines.extend(self._generate_rollback_plan())
        lines.extend(self._generate_validation())
        lines.extend(self._generate_footer())

        # Write to file
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

        logger.info(f"Migration plan saved to {output_file}")
        return str(output_file)

    def _generate_header(self) -> List[str]:
        """Generate header section."""
        today = datetime.now().strftime('%Y-%m-%d')
        return [
            f"# {self.source_table} → {self.target_table}",
            "## Migration Plan & Cutover Strategy",
            "",
            f"**Date:** {today}",
            f"**Source Table:** {self.source_table} ({self.source_count:,} records)",
            f"**Target Table:** {self.target_table} ({self.target_count:,} records)",
            "**Migration Type:** Table Consolidation",
            "",
            "---",
            "",
        ]

    def _generate_executive_summary(self) -> List[str]:
        """Generate executive summary."""
        return [
            "## Executive Summary",
            "",
            f"This migration consolidates **{self.source_table}** functionality into **{self.target_table}** by:",
            f"- Adding **{len(self.missing_fields)} missing fields** to the target table",
            f"- Migrating **{self.source_count:,} records** from source to target",
            f"- Updating automations and views to use the consolidated table",
            "",
            "### Critical Success Factors",
            "",
            "1. **No Data Loss**: All fields must be preserved",
            "2. **Zero Downtime**: Automations must continue working during migration",
            "3. **Rollback Ready**: Ability to revert if issues arise",
            "4. **Tested Workflows**: All workflows must function post-migration",
            "",
            "---",
            "",
        ]

    def _generate_field_migration(self) -> List[str]:
        """Generate field migration section."""
        lines = [
            "## Phase 1: Field Migration",
            "",
            f"### Missing Fields to Add ({len(self.missing_fields)} fields)",
            "",
        ]

        if not self.missing_fields:
            lines.append("✅ No missing fields - target table already has all required fields.")
            lines.extend(["", "---", ""])
            return lines

        # Group fields by type
        fields_by_type = {}
        for field_name in self.missing_fields:
            field_info = next((f for f in self.source_fields if f['name'] == field_name), None)
            if field_info:
                field_type = field_info.get('type', 'unknown')
                if field_type not in fields_by_type:
                    fields_by_type[field_type] = []
                fields_by_type[field_type].append(field_info)

        # List fields by type
        for field_type, fields in sorted(fields_by_type.items()):
            lines.append(f"#### {field_type} ({len(fields)} fields)")
            lines.append("")
            for field in fields[:10]:  # Show first 10
                field_name = field['name']
                lines.append(f"- `{field_name}`")
            if len(fields) > 10:
                lines.append(f"- _(and {len(fields) - 10} more...)_")
            lines.append("")

        lines.extend([
            "### Field Creation Steps",
            "",
            "**IMPORTANT:** Create all missing fields in the target table before data migration.",
            "",
            "1. Review field list above",
            "2. Create fields manually in Airtable UI (recommended)",
            "3. Verify field types and options match source",
            "4. Test with sample data",
            "",
            "**Estimated Time:** 2-4 hours",
            "",
            "---",
            "",
        ])

        return lines

    def _generate_data_migration(self) -> List[str]:
        """Generate data migration section."""
        return [
            "## Phase 2: Data Migration",
            "",
            "### Migration Strategy",
            "",
            "**Option A: Merge Records (RECOMMENDED)**",
            "- Match records between tables using a unique identifier",
            "- Update existing target records with source data",
            "- Append source-only records as new records",
            "",
            "**Option B: Full Append**",
            "- Add all source records as new records in target",
            "- Risk: Potential duplicates",
            "",
            "**Option C: Selective Migration**",
            "- Only migrate records not in target",
            "- Requires manual reconciliation",
            "",
            "### Migration Script",
            "",
            "```python",
            "from airtable_utils import Config, AirtableClient",
            "",
            "config = Config.for_airtable_only()",
            "client = AirtableClient(config.airtable_api_key, config.airtable_base_id)",
            "",
            "# Fetch source records",
            f"source_records = client.get_all_records('{self.source_table}')",
            f"print(f'Migrating {{len(source_records)}} records...')",
            "",
            "# Migrate each record",
            "for record in source_records:",
            "    fields = record.get('fields', {})",
            f"    client.create_record('{self.target_table}', fields)",
            "    # Add rate limiting: time.sleep(0.2)",
            "",
            "print('Migration complete!')",
            "```",
            "",
            "**Estimated Time:** 30-60 minutes",
            "",
            "---",
            "",
        ]

    def _generate_automation_migration(self) -> List[str]:
        """Generate automation migration section."""
        return [
            "## Phase 3: Automation Migration",
            "",
            "### Steps",
            "",
            "1. **Inventory Existing Automations**",
            f"   - List all automations using `{self.source_table}`",
            "   - Document trigger types and actions",
            "   - Identify dependencies",
            "",
            "2. **Duplicate Automations**",
            "   - Create copies of each automation",
            f"   - Change table reference to `{self.target_table}`",
            "   - Update field mappings",
            "   - Test thoroughly",
            "",
            "3. **Parallel Running Period**",
            "   - Run both old and new automations for 1-2 weeks",
            "   - Monitor for discrepancies",
            "   - Verify new automations work correctly",
            "",
            "4. **Deprecate Old Automations**",
            "   - Turn off old automations",
            "   - Keep for 30 days before deleting",
            "",
            "**Estimated Time:** 4-8 hours",
            "",
            "---",
            "",
        ]

    def _generate_cutover_plan(self) -> List[str]:
        """Generate cutover plan section."""
        return [
            "## Phase 4: Cutover Plan",
            "",
            "### Pre-Migration Checklist",
            "",
            "- [ ] **Backup all data** (export both tables to CSV)",
            "- [ ] **Document all automations** (screenshot triggers/actions)",
            "- [ ] **Create test environment** (duplicate base if possible)",
            "- [ ] **Identify stakeholders** (who uses source table?)",
            "- [ ] **Schedule maintenance window** (during low-usage period)",
            "- [ ] **Prepare rollback plan** (see Phase 5)",
            "",
            "### Migration Timeline",
            "",
            "#### Week 1: Preparation",
            f"- Create missing fields in `{self.target_table}`",
            "- Test field creation",
            "- Document all automations",
            "",
            "#### Week 2: Testing",
            "- Dry run data migration script",
            "- Duplicate all automations",
            "- Test new automations with sample data",
            "",
            "#### Week 3: Cutover",
            "- **MAINTENANCE WINDOW**",
            f"- Set `{self.source_table}` to read-only",
            "- Run data migration",
            "- Verify data integrity",
            "- Enable new automations",
            "",
            "#### Week 4: Monitoring",
            "- Monitor automation performance",
            "- Collect user feedback",
            "- Address any issues",
            "",
            "### Cutover Day Procedures",
            "",
            "```",
            "T-1 Hour: Pre-Flight Checks",
            "├── [ ] Export source table to CSV (backup)",
            "├── [ ] Export target table to CSV (backup)",
            "├── [ ] Verify all new fields exist in target",
            "└── [ ] Notify team: \"Migration starting in 1 hour\"",
            "",
            "T+0: Migration Start",
            f"├── [ ] Set {self.source_table} to read-only",
            "├── [ ] Start migration script",
            "└── [ ] Monitor progress",
            "",
            "T+30min: Verification",
            "├── [ ] Check record counts match",
            "├── [ ] Spot check 20 random records",
            "├── [ ] Verify all fields populated",
            "└── [ ] Test key automations",
            "",
            "T+1hr: Go/No-Go Decision",
            "├── DECISION POINT: Proceed or Rollback?",
            "├── If GO: Enable new automations",
            "└── If NO-GO: Execute rollback (see Phase 5)",
            "```",
            "",
            "---",
            "",
        ]

    def _generate_rollback_plan(self) -> List[str]:
        """Generate rollback plan section."""
        return [
            "## Phase 5: Rollback Plan",
            "",
            "### Rollback Triggers",
            "",
            "Execute rollback if ANY of these occur:",
            "- Data loss detected",
            "- Automations failing at >10% rate",
            "- Critical workflow broken",
            "- Stakeholder escalation",
            f"- More than 5% of records have data integrity issues",
            "",
            "### Rollback Procedure (< 2 hours after cutover)",
            "",
            "```",
            "1. IMMEDIATELY disable all new automations",
            "2. Re-enable all old automations",
            f"3. Restore {self.source_table} write permissions",
            "4. Communicate rollback to team",
            "5. Analyze what went wrong",
            "6. Fix issues and reschedule migration",
            "```",
            "",
            "### Rollback Procedure (> 2 hours after cutover)",
            "",
            "If new data has been created since cutover:",
            "```",
            "1. Export new data created in target since cutover",
            "2. Disable new automations",
            "3. Re-enable old automations",
            "4. Import new data back to source (if applicable)",
            "5. Investigate and fix issues",
            "6. Plan re-migration",
            "```",
            "",
            "---",
            "",
        ]

    def _generate_validation(self) -> List[str]:
        """Generate validation section."""
        return [
            "## Phase 6: Post-Migration Validation",
            "",
            "### Data Integrity Checks",
            "",
            "```python",
            "from airtable_utils import AirtableClient, Config",
            "",
            "config = Config.for_airtable_only()",
            "client = AirtableClient(config.airtable_api_key, config.airtable_base_id)",
            "",
            "# Check 1: Record count",
            f"source_count = len(client.get_all_records('{self.source_table}'))",
            f"target_count = len(client.get_all_records('{self.target_table}'))",
            "",
            "print(f'Source: {source_count}')",
            "print(f'Target: {target_count}')",
            f"print(f'Expected: ~{self.source_count + self.target_count:,}')",
            "",
            "# Check 2: Sample verification",
            "# Manually compare 10 random records between tables",
            "```",
            "",
            "### Success Criteria",
            "",
            f"- [ ] Record count: Target has ~{self.source_count + self.target_count:,} records",
            "- [ ] All fields migrated successfully",
            "- [ ] Automation success rate > 95%",
            "- [ ] No user-reported issues for 1 week",
            "- [ ] All views working correctly",
            "",
            "---",
            "",
        ]

    def _generate_footer(self) -> List[str]:
        """Generate footer section."""
        today = datetime.now().strftime('%Y-%m-%d')
        return [
            "## Summary",
            "",
            "### Timeline",
            "- **Preparation:** 1-2 weeks",
            "- **Execution:** 2-4 hours",
            "- **Monitoring:** 1-2 weeks",
            "- **Total:** 3-5 weeks",
            "",
            "### Risk Assessment",
            "",
            "| Risk | Impact | Probability | Mitigation |",
            "|------|--------|-------------|------------|",
            "| Data loss | 🔴 High | Low | Full backup; test environment |",
            "| Automation failures | 🟡 Medium | Medium | Parallel running; thorough testing |",
            "| User confusion | 🟢 Low | High | Clear communication; training |",
            "",
            "### Next Steps",
            "",
            "1. Review this plan with stakeholders",
            f"2. Create missing fields in `{self.target_table}`",
            "3. Test migration script in sandbox",
            "4. Schedule cutover date",
            "5. Execute migration",
            "",
            "---",
            "",
            f"**Generated by:** Airtable Utils Migration Plan Generator",
            f"**Date:** {today}",
            f"**Source → Target:** {self.source_table} → {self.target_table}",
            "",
        ]
