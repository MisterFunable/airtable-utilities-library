"""
Automation Documenter for Airtable.

Documents existing automations with their purposes, tables used,
and interfaces, generating comprehensive markdown documentation.
"""

import json
import yaml
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from ..core import Config, AirtableClient, setup_logging

logger = setup_logging(__name__)


class AutomationDocumenter:
    """
    Documents Airtable automations and generates markdown reports.

    Reads automation configurations and generates documentation including:
    - Automation purpose and description
    - Tables and fields accessed
    - Trigger conditions
    - Actions performed
    - Dependencies and relationships

    Usage:
        documenter = AutomationDocumenter()
        documenter.load_automations("automations.yaml")
        documenter.validate_references()
        documenter.generate_markdown("automations_docs.md")
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize the Automation Documenter.

        Args:
            config: Optional Config instance
        """
        self.config = config or Config.for_airtable_only()
        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

        self.automations: List[Dict] = []
        self._table_names: Optional[Set[str]] = None
        self._validation_results: Optional[Dict] = None

    def load_automations(self, config_path: str) -> List[Dict]:
        """
        Load automation configurations from YAML or JSON file.

        Expected format:
        ```yaml
        automations:
          - name: "Sync Projects to Tasks"
            purpose: "Automatically create tasks when a project is created"
            trigger:
              type: "record_created"
              table: "Projects"
            actions:
              - type: "create_record"
                table: "Tasks"
                fields:
                  - "Name"
                  - "Project"
                  - "Status"
            tables_used:
              - "Projects"
              - "Tasks"
            interfaces_used:
              - "Project Dashboard"
        ```

        Args:
            config_path: Path to YAML or JSON configuration file

        Returns:
            List of automation configurations
        """
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(path, 'r', encoding='utf-8') as f:
            if path.suffix in ('.yaml', '.yml'):
                config = yaml.safe_load(f)
            elif path.suffix == '.json':
                config = json.load(f)
            else:
                raise ValueError(f"Unsupported file format: {path.suffix}")

        self.automations = config.get('automations', [])
        logger.info(f"Loaded {len(self.automations)} automation configurations")

        return self.automations

    def scan_base_for_automations(self) -> List[Dict]:
        """
        Scan the base and infer potential automations from data patterns.

        Analyzes:
        - Recently modified records
        - Formula fields that might be automation-driven
        - Linked record patterns

        Returns:
            List of inferred automation configurations
        """
        logger.info("Scanning base for automation patterns...")

        if self._table_names is None:
            self._table_names = set(self.airtable.list_tables())

        inferred = []

        for table_name in self._table_names:
            try:
                # Get table schema
                table = self.airtable.get_table(table_name)
                schema = table.schema()

                # Look for formula fields (might indicate automation logic)
                for field in schema.fields:
                    if field.type == "formula":
                        options = getattr(field, "options", {})
                        formula = options.get("formula", "")

                        if formula:
                            inferred.append({
                                "name": f"Formula: {table_name}.{field.name}",
                                "purpose": "Automated calculation",
                                "type": "formula",
                                "table": table_name,
                                "field": field.name,
                                "formula": formula,
                                "confidence": "detected"
                            })

                    # Look for rollup fields (indicate cross-table aggregation)
                    elif field.type == "rollup":
                        inferred.append({
                            "name": f"Rollup: {table_name}.{field.name}",
                            "purpose": "Cross-table data aggregation",
                            "type": "rollup",
                            "table": table_name,
                            "field": field.name,
                            "confidence": "detected"
                        })

            except Exception as e:
                logger.error(f"Error scanning {table_name}: {e}")

        logger.info(f"Inferred {len(inferred)} potential automations")
        return inferred

    def validate_references(self) -> Dict[str, Any]:
        """
        Validate that all referenced tables and fields exist.

        Returns:
            Dictionary with validation results
        """
        logger.info("Validating automation references...")

        if self._table_names is None:
            self._table_names = set(self.airtable.list_tables())

        validation = {
            "valid": [],
            "invalid_tables": [],
            "warnings": []
        }

        for automation in self.automations:
            name = automation.get("name", "Unnamed")
            tables_used = automation.get("tables_used", [])

            # Check tables exist
            for table in tables_used:
                if table not in self._table_names:
                    validation["invalid_tables"].append({
                        "automation": name,
                        "table": table,
                        "issue": "Table does not exist in base"
                    })
                else:
                    validation["valid"].append({
                        "automation": name,
                        "table": table
                    })

            # Check if trigger table exists
            trigger = automation.get("trigger", {})
            trigger_table = trigger.get("table")
            if trigger_table and trigger_table not in self._table_names:
                validation["invalid_tables"].append({
                    "automation": name,
                    "table": trigger_table,
                    "issue": "Trigger table does not exist"
                })

            # Check if actions reference valid tables
            actions = automation.get("actions", [])
            for action in actions:
                action_table = action.get("table")
                if action_table and action_table not in self._table_names:
                    validation["invalid_tables"].append({
                        "automation": name,
                        "table": action_table,
                        "issue": f"Action table does not exist"
                    })

        self._validation_results = validation

        logger.info(f"Validation complete: {len(validation['valid'])} valid, "
                   f"{len(validation['invalid_tables'])} issues found")

        return validation

    def generate_markdown(self, output_path: str) -> str:
        """
        Generate comprehensive markdown documentation.

        Args:
            output_path: Path for output markdown file

        Returns:
            Path to generated file
        """
        logger.info("Generating markdown documentation...")

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        # Prepare content
        content = []

        # Header
        content.append("# Airtable Automations Documentation\n")
        content.append(f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n")
        content.append(f"*Base ID: {self.config.airtable_base_id}*\n\n")

        # Table of Contents
        content.append("## Table of Contents\n")
        for i, automation in enumerate(self.automations, 1):
            name = automation.get("name", f"Automation {i}")
            anchor = name.lower().replace(" ", "-").replace("'", "")
            content.append(f"{i}. [{name}](#{anchor})\n")
        content.append("\n")

        # Summary
        content.append("## Summary\n\n")
        content.append(f"Total Automations: **{len(self.automations)}**\n\n")

        if self._table_names:
            all_tables_used = set()
            for automation in self.automations:
                all_tables_used.update(automation.get("tables_used", []))
            content.append(f"Tables Involved: **{len(all_tables_used)}**\n\n")

        # Validation results
        if self._validation_results:
            issues = len(self._validation_results["invalid_tables"])
            if issues > 0:
                content.append(f"⚠️ **{issues} validation issues found** (see details below)\n\n")
            else:
                content.append("✅ **All references validated successfully**\n\n")

        content.append("---\n\n")

        # Detail each automation
        for i, automation in enumerate(self.automations, 1):
            name = automation.get("name", f"Automation {i}")
            content.append(f"## {i}. {name}\n\n")

            # Purpose
            purpose = automation.get("purpose", "No purpose specified")
            content.append(f"**Purpose:** {purpose}\n\n")

            # Status/Type
            status = automation.get("status", "active")
            content.append(f"**Status:** `{status}`\n\n")

            # Trigger
            trigger = automation.get("trigger", {})
            if trigger:
                content.append("### Trigger\n\n")
                trigger_type = trigger.get("type", "Unknown")
                trigger_table = trigger.get("table", "Unknown")
                content.append(f"- **Type:** {trigger_type}\n")
                content.append(f"- **Table:** `{trigger_table}`\n")

                if "conditions" in trigger:
                    content.append(f"- **Conditions:** {trigger['conditions']}\n")

                content.append("\n")

            # Actions
            actions = automation.get("actions", [])
            if actions:
                content.append("### Actions\n\n")
                for j, action in enumerate(actions, 1):
                    action_type = action.get("type", "Unknown")
                    action_table = action.get("table", "N/A")
                    content.append(f"{j}. **{action_type}**\n")
                    content.append(f"   - Table: `{action_table}`\n")

                    if "fields" in action:
                        content.append(f"   - Fields: {', '.join(f'`{f}`' for f in action['fields'])}\n")

                    if "description" in action:
                        content.append(f"   - Description: {action['description']}\n")

                    content.append("\n")

            # Tables Used
            tables_used = automation.get("tables_used", [])
            if tables_used:
                content.append("### Tables Used\n\n")
                for table in tables_used:
                    exists = "✅" if self._table_names and table in self._table_names else "❌"
                    content.append(f"- {exists} `{table}`\n")
                content.append("\n")

            # Interfaces
            interfaces = automation.get("interfaces_used", [])
            if interfaces:
                content.append("### Interfaces\n\n")
                for interface in interfaces:
                    content.append(f"- {interface}\n")
                content.append("\n")

            # Dependencies
            dependencies = automation.get("dependencies", [])
            if dependencies:
                content.append("### Dependencies\n\n")
                for dep in dependencies:
                    content.append(f"- {dep}\n")
                content.append("\n")

            # Notes
            notes = automation.get("notes", "")
            if notes:
                content.append("### Notes\n\n")
                content.append(f"{notes}\n\n")

            content.append("---\n\n")

        # Validation Issues
        if self._validation_results and self._validation_results["invalid_tables"]:
            content.append("## Validation Issues\n\n")
            for issue in self._validation_results["invalid_tables"]:
                content.append(f"- ❌ **{issue['automation']}**: {issue['issue']}\n")
                content.append(f"  - Table: `{issue['table']}`\n\n")

        # Write to file
        with open(path, 'w', encoding='utf-8') as f:
            f.write(''.join(content))

        logger.info(f"Documentation saved to {path}")
        return str(path)

    def create_automation_template(self, output_path: str = "automations_template.yaml") -> str:
        """
        Create a template YAML file for documenting automations.

        Args:
            output_path: Path for template file

        Returns:
            Path to created template
        """
        template = {
            "automations": [
                {
                    "name": "Example: Sync Projects to Tasks",
                    "purpose": "Automatically create tasks when a project is created",
                    "status": "active",
                    "trigger": {
                        "type": "record_created",
                        "table": "Projects",
                        "conditions": "When Status is set to Active"
                    },
                    "actions": [
                        {
                            "type": "create_record",
                            "table": "Tasks",
                            "description": "Create a default task for the new project",
                            "fields": ["Name", "Project", "Status", "Assignee"]
                        },
                        {
                            "type": "send_notification",
                            "description": "Notify project manager",
                            "fields": ["Email"]
                        }
                    ],
                    "tables_used": ["Projects", "Tasks", "Users"],
                    "interfaces_used": ["Project Dashboard", "Task Board"],
                    "dependencies": ["User must be assigned", "Status field populated"],
                    "notes": "This automation runs every time a new project is created"
                },
                {
                    "name": "Example: Update Status on Completion",
                    "purpose": "Update project status when all tasks are completed",
                    "status": "active",
                    "trigger": {
                        "type": "record_updated",
                        "table": "Tasks",
                        "conditions": "When Status changes to Complete"
                    },
                    "actions": [
                        {
                            "type": "update_record",
                            "table": "Projects",
                            "description": "Check if all tasks complete, update project status",
                            "fields": ["Status", "Completion Date"]
                        }
                    ],
                    "tables_used": ["Tasks", "Projects"],
                    "interfaces_used": ["Task Board"],
                    "dependencies": [],
                    "notes": "Uses rollup to count completed tasks"
                }
            ]
        }

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, 'w', encoding='utf-8') as f:
            yaml.dump(template, f, default_flow_style=False, sort_keys=False)

        logger.info(f"Template created at {path}")
        return str(path)

    def generate_diagram_mermaid(self) -> str:
        """
        Generate a Mermaid diagram showing automation flow.

        Returns:
            Mermaid diagram as string
        """
        lines = ["```mermaid", "graph TD"]

        for i, automation in enumerate(self.automations):
            auto_id = f"A{i}"
            name = automation.get("name", f"Automation {i}")

            # Add automation node
            lines.append(f'    {auto_id}["{name}"]')

            # Add trigger
            trigger = automation.get("trigger", {})
            if trigger:
                trigger_table = trigger.get("table", "Unknown")
                trigger_id = f"T{i}"
                lines.append(f'    {trigger_id}(["{trigger_table}"])')
                lines.append(f'    {trigger_id} -->|triggers| {auto_id}')

            # Add actions
            actions = automation.get("actions", [])
            for j, action in enumerate(actions):
                action_table = action.get("table", "Unknown")
                action_id = f"A{i}_{j}"
                lines.append(f'    {action_id}["{action_table}"]')
                lines.append(f'    {auto_id} -->|{action.get("type", "action")}| {action_id}')

        lines.append("```")

        return "\n".join(lines)
