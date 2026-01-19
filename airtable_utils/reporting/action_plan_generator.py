"""
Action Plan Generator.

Analyzes CSV reports and generates prioritized ACTION_PLAN.md with cleanup recommendations.
"""

import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

from ..core import setup_logging

logger = setup_logging(__name__)


class ActionPlanGenerator:
    """
    Generates ACTION_PLAN.md from CSV analysis reports.

    Analyzes:
    - Duplicate link fields (from link_analysis_duplicates.csv)
    - Unused link fields (from link_analysis_unused.csv)
    - Large tables (from schema_fields.csv and usage.csv)
    - Complex tables with many computed fields

    Usage:
        generator = ActionPlanGenerator("reports/")
        generator.analyze()
        generator.generate_plan("reports/ACTION_PLAN.md")
    """

    def __init__(self, reports_dir: str = "reports"):
        """
        Initialize the Action Plan Generator.

        Args:
            reports_dir: Directory containing CSV reports
        """
        self.reports_dir = Path(reports_dir)
        self.duplicates = []
        self.unused = []
        self.table_stats = {}
        self.field_stats = {}

    def analyze(self) -> None:
        """Analyze all CSV reports."""
        logger.info("Analyzing CSV reports...")

        self._load_duplicates()
        self._load_unused()
        self._load_table_stats()
        self._load_field_stats()

        logger.info("Analysis complete")

    def _load_duplicates(self) -> None:
        """Load duplicate link fields."""
        csv_file = self.reports_dir / "link_analysis_duplicates.csv"
        if not csv_file.exists():
            logger.warning(f"File not found: {csv_file}")
            return

        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            self.duplicates = list(reader)

        logger.info(f"Loaded {len(self.duplicates)} duplicate link sets")

    def _load_unused(self) -> None:
        """Load unused link fields."""
        csv_file = self.reports_dir / "link_analysis_unused.csv"
        if not csv_file.exists():
            logger.warning(f"File not found: {csv_file}")
            return

        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            self.unused = list(reader)

        logger.info(f"Loaded {len(self.unused)} unused link fields")

    def _load_table_stats(self) -> None:
        """Load table statistics."""
        csv_file = self.reports_dir / "usage.csv"
        if not csv_file.exists():
            logger.warning(f"File not found: {csv_file}")
            return

        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                table = row.get('Table', '')
                if table and table != 'TOTAL':
                    self.table_stats[table] = {
                        'records': int(row.get('Records', 0)),
                        'fields': int(row.get('Fields', 0)),
                        'computed': int(row.get('Computed Fields', 0)),
                    }

        logger.info(f"Loaded stats for {len(self.table_stats)} tables")

    def _load_field_stats(self) -> None:
        """Load field statistics."""
        csv_file = self.reports_dir / "schema_fields.csv"
        if not csv_file.exists():
            logger.warning(f"File not found: {csv_file}")
            return

        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                table = row.get('Table', '')
                if table not in self.field_stats:
                    self.field_stats[table] = {'fields': [], 'link_count': 0}

                self.field_stats[table]['fields'].append(row)
                if row.get('Type') == 'multipleRecordLinks':
                    self.field_stats[table]['link_count'] += 1

        logger.info(f"Loaded field stats for {len(self.field_stats)} tables")

    def generate_plan(self, output_path: str) -> str:
        """
        Generate ACTION_PLAN.md file.

        Args:
            output_path: Path for output file

        Returns:
            Path to generated file
        """
        logger.info("Generating ACTION_PLAN.md...")

        # Build sections
        lines = []
        lines.extend(self._generate_header())
        lines.extend(self._generate_priority_matrix())
        lines.extend(self._generate_p0_actions())
        lines.extend(self._generate_p1_actions())
        lines.extend(self._generate_p2_actions())
        lines.extend(self._generate_metrics())
        lines.extend(self._generate_footer())

        # Write to file
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

        logger.info(f"Action plan saved to {output_file}")
        return str(output_file)

    def _generate_header(self) -> List[str]:
        """Generate header section."""
        today = datetime.now().strftime('%Y-%m-%d')
        return [
            "# Airtable Base Cleanup - Action Plan",
            "",
            f"**Generated:** {today}",
            "**Status:** Ready for Review",
            "",
            "---",
            "",
            "## Overview",
            "",
            "This action plan was automatically generated from base analysis.",
            "It prioritizes cleanup tasks based on impact and effort.",
            "",
        ]

    def _generate_priority_matrix(self) -> List[str]:
        """Generate priority matrix."""
        lines = [
            "## Priority Matrix",
            "",
            "| Priority | Task | Count | Impact | Effort |",
            "|----------|------|-------|--------|--------|",
        ]

        # P0: Remove unused fields
        if self.unused:
            lines.append(f"| 🔴 P0 | Remove unused link fields | {len(self.unused)} | HIGH | LOW |")

        # P0: Consolidate duplicates
        if self.duplicates:
            lines.append(f"| 🔴 P0 | Consolidate duplicate link fields | {len(self.duplicates)} | HIGH | MEDIUM |")

        # P1: Large tables
        large_tables = [t for t, s in self.table_stats.items() if s['fields'] > 100]
        if large_tables:
            lines.append(f"| 🟡 P1 | Normalize large tables | {len(large_tables)} | MEDIUM | HIGH |")

        # P2: Complex computed fields
        complex_tables = [t for t, s in self.table_stats.items() if s['computed'] > 15]
        if complex_tables:
            lines.append(f"| 🟢 P2 | Optimize computed fields | {len(complex_tables)} | MEDIUM | MEDIUM |")

        lines.extend(["", "---", ""])
        return lines

    def _generate_p0_actions(self) -> List[str]:
        """Generate P0 priority actions."""
        lines = [
            "## 🔴 Priority 0: Critical Cleanup",
            "",
        ]

        # Unused fields
        if self.unused:
            lines.extend([
                "### Action 1: Remove Unused Link Fields",
                "",
                f"**Objective:** Delete {len(self.unused)} unused link fields",
                "",
                "**Fields to Remove:**",
                "",
            ])

            for field in self.unused[:10]:  # Show first 10
                table = field.get('Source Table', '')
                field_name = field.get('Link Field', '')
                lines.append(f"- `{table}`: `{field_name}`")

            if len(self.unused) > 10:
                lines.append(f"- _(and {len(self.unused) - 10} more...)_")

            lines.extend([
                "",
                "**Implementation:**",
                "1. Backup base before deletion",
                "2. Verify fields are truly unused in all views/automations",
                "3. Delete fields one at a time",
                "4. Monitor for 24 hours",
                "",
                "**Estimated Effort:** 2-4 hours",
                "**Risk:** Low - fields are unused",
                "",
            ])

        # Duplicate fields
        if self.duplicates:
            lines.extend([
                "### Action 2: Consolidate Duplicate Link Fields",
                "",
                f"**Objective:** Consolidate {len(self.duplicates)} duplicate link field sets",
                "",
                "**Duplicate Sets Found:**",
                "",
            ])

            # Group duplicates by source table
            by_table = defaultdict(list)
            for dup in self.duplicates:
                source = dup.get('Source Table', '')
                by_table[source].append(dup)

            for table, dups in list(by_table.items())[:5]:  # Show first 5 tables
                lines.append(f"**{table}:**")
                for dup in dups[:3]:  # Show first 3 per table
                    target = dup.get('Target Table', '')
                    count = dup.get('Count', '0')
                    lines.append(f"- Links to `{target}`: {count} duplicate fields")
                lines.append("")

            lines.extend([
                "**Implementation:**",
                "1. Identify which field to keep (most used)",
                "2. Migrate data to primary field",
                "3. Update views/automations",
                "4. Delete redundant fields",
                "",
                "**Estimated Effort:** 1-2 hours per duplicate set",
                f"**Risk:** Medium - affects {sum(len(dups) for dups in by_table.values())} tables",
                "",
            ])

        lines.append("---\n")
        return lines

    def _generate_p1_actions(self) -> List[str]:
        """Generate P1 priority actions."""
        lines = [
            "## 🟡 Priority 1: Table Optimization",
            "",
        ]

        # Large tables
        large_tables = [(t, s) for t, s in self.table_stats.items() if s['fields'] > 100]
        if large_tables:
            large_tables.sort(key=lambda x: x[1]['fields'], reverse=True)

            lines.extend([
                "### Action 3: Normalize Large Tables",
                "",
                f"**Objective:** Reduce complexity of {len(large_tables)} tables with >100 fields",
                "",
                "**Tables to Normalize:**",
                "",
            ])

            for table, stats in large_tables[:5]:
                fields = stats['fields']
                records = stats['records']
                lines.append(f"- **{table}**: {fields} fields, {records:,} records")

            lines.extend([
                "",
                "**Strategies:**",
                "1. Extract historical data to separate tables",
                "2. Move rarely-used fields to related tables",
                "3. Archive deprecated fields",
                "4. Create junction tables for many-to-many relationships",
                "",
                "**Estimated Effort:** 8-12 hours per table",
                "**Risk:** High - requires careful migration planning",
                "",
            ])

        lines.append("---\n")
        return lines

    def _generate_p2_actions(self) -> List[str]:
        """Generate P2 priority actions."""
        lines = [
            "## 🟢 Priority 2: Performance Optimization",
            "",
        ]

        # Complex computed fields
        complex_tables = [(t, s) for t, s in self.table_stats.items() if s['computed'] > 15]
        if complex_tables:
            complex_tables.sort(key=lambda x: x[1]['computed'], reverse=True)

            lines.extend([
                "### Action 4: Optimize Computed Fields",
                "",
                f"**Objective:** Reduce computed field complexity in {len(complex_tables)} tables",
                "",
                "**Tables with Many Computed Fields:**",
                "",
            ])

            for table, stats in complex_tables[:5]:
                computed = stats['computed']
                total = stats['fields']
                pct = (computed / total * 100) if total > 0 else 0
                lines.append(f"- **{table}**: {computed} computed fields ({pct:.0f}% of total)")

            lines.extend([
                "",
                "**Strategies:**",
                "1. Materialize frequently-accessed computations",
                "2. Simplify complex nested formulas",
                "3. Replace lookups with direct links where possible",
                "4. Use automations for complex calculations",
                "",
                "**Estimated Effort:** 4-6 hours per table",
                "**Risk:** Low - mostly optimization",
                "",
            ])

        lines.append("---\n")
        return lines

    def _generate_metrics(self) -> List[str]:
        """Generate metrics section."""
        total_tables = len(self.table_stats)
        total_fields = sum(s['fields'] for s in self.table_stats.values())
        total_computed = sum(s['computed'] for s in self.table_stats.values())

        lines = [
            "## Current Metrics",
            "",
            "### Base Statistics",
            f"- **Total Tables:** {total_tables}",
            f"- **Total Fields:** {total_fields:,}",
            f"- **Computed Fields:** {total_computed:,} ({total_computed/total_fields*100:.1f}% of total)",
            f"- **Duplicate Link Sets:** {len(self.duplicates)}",
            f"- **Unused Link Fields:** {len(self.unused)}",
            "",
            "### Target Metrics (After Cleanup)",
            f"- **Duplicate Link Sets:** 0 (currently {len(self.duplicates)})",
            f"- **Unused Link Fields:** 0 (currently {len(self.unused)})",
            "- **Tables with >100 fields:** <5",
            "- **Average computed fields:** <10 per table",
            "",
        ]

        return lines

    def _generate_footer(self) -> List[str]:
        """Generate footer section."""
        today = datetime.now().strftime('%Y-%m-%d')
        return [
            "---",
            "",
            "## Next Steps",
            "",
            "1. Review this action plan with stakeholders",
            "2. Prioritize actions based on team capacity",
            "3. Create backup before any destructive operations",
            "4. Test changes in duplicate base first",
            "5. Execute P0 actions within 2 weeks",
            "6. Re-run analysis after each major change",
            "",
            "---",
            "",
            f"**Generated by:** Airtable Utils Action Plan Generator",
            f"**Date:** {today}",
            f"**Source:** CSV analysis in `{self.reports_dir}`",
            "",
        ]
