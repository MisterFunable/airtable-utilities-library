"""
Field mapping utilities for Airtable data transformations.

Provides flexible field mapping with type-aware transformations
for importing data into Airtable.
"""

from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from ..core.utils import format_date, parse_multi_value


class FieldType(Enum):
    """Supported Airtable field types."""
    TEXT = "text"
    SINGLE_SELECT = "single_select"
    MULTI_SELECT = "multi_select"
    DATE = "date"
    NUMBER = "number"
    CHECKBOX = "checkbox"
    URL = "url"
    EMAIL = "email"


class FieldMapper:
    """
    Maps and transforms fields from source data to Airtable format.

    Supports type-aware transformations for different Airtable field types.

    Usage:
        mapper = FieldMapper()
        mapper.add_mapping("Issue key", "Issue key", FieldType.TEXT)
        mapper.add_mapping("Labels", "Labels", FieldType.MULTI_SELECT)
        mapper.add_mapping("Created date", "Created date", FieldType.DATE)

        airtable_fields = mapper.map_row(csv_row)
    """

    def __init__(self):
        """Initialize the field mapper."""
        self._mappings: Dict[str, tuple] = {}  # source_field -> (target_field, field_type, transform)

    def add_mapping(
        self,
        source_field: str,
        target_field: str,
        field_type: FieldType = FieldType.TEXT,
        transform: Optional[Callable[[Any], Any]] = None
    ) -> "FieldMapper":
        """
        Add a field mapping.

        Args:
            source_field: Field name in source data
            target_field: Field name in Airtable
            field_type: Airtable field type
            transform: Optional custom transformation function

        Returns:
            Self for method chaining
        """
        self._mappings[source_field] = (target_field, field_type, transform)
        return self

    def add_mappings(self, mappings: Dict[str, str]) -> "FieldMapper":
        """
        Add multiple simple text mappings.

        Args:
            mappings: Dictionary of source_field -> target_field

        Returns:
            Self for method chaining
        """
        for source, target in mappings.items():
            self.add_mapping(source, target)
        return self

    def _transform_value(
        self,
        value: Any,
        field_type: FieldType,
        custom_transform: Optional[Callable] = None
    ) -> Any:
        """Transform a value based on field type."""
        if custom_transform:
            return custom_transform(value)

        if value is None or (isinstance(value, str) and not value.strip()):
            return None

        if isinstance(value, str):
            value = value.strip()

        if field_type == FieldType.TEXT:
            return str(value)

        elif field_type == FieldType.SINGLE_SELECT:
            return str(value)

        elif field_type == FieldType.MULTI_SELECT:
            if isinstance(value, list):
                return value
            return parse_multi_value(str(value))

        elif field_type == FieldType.DATE:
            return format_date(str(value))

        elif field_type == FieldType.NUMBER:
            try:
                if "." in str(value):
                    return float(value)
                return int(value)
            except (ValueError, TypeError):
                return None

        elif field_type == FieldType.CHECKBOX:
            if isinstance(value, bool):
                return value
            return str(value).lower() in ("true", "yes", "1", "on")

        elif field_type in (FieldType.URL, FieldType.EMAIL):
            return str(value)

        return value

    def map_row(self, row: Dict[str, Any]) -> Dict[str, Any]:
        """
        Map a single row of data to Airtable fields.

        Args:
            row: Source data row (e.g., from CSV)

        Returns:
            Dictionary of Airtable fields
        """
        fields = {}

        for source_field, (target_field, field_type, transform) in self._mappings.items():
            value = row.get(source_field)

            if value is None:
                continue

            transformed = self._transform_value(value, field_type, transform)

            if transformed is not None:
                fields[target_field] = transformed

        return fields

    def map_rows(self, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Map multiple rows of data to Airtable fields.

        Args:
            rows: List of source data rows

        Returns:
            List of Airtable field dictionaries
        """
        return [self.map_row(row) for row in rows]

    @classmethod
    def for_jira_export(cls) -> "FieldMapper":
        """
        Create a mapper configured for typical JIRA CSV exports.

        Returns:
            Pre-configured FieldMapper instance
        """
        mapper = cls()
        mapper.add_mapping("Issue key", "Issue key", FieldType.TEXT)
        mapper.add_mapping("Summary", "Summary", FieldType.TEXT)
        mapper.add_mapping("Status", "Status", FieldType.SINGLE_SELECT)
        mapper.add_mapping("Assignee", "Assignee", FieldType.SINGLE_SELECT)
        mapper.add_mapping("Reporter", "Reporter", FieldType.SINGLE_SELECT)
        mapper.add_mapping("Priority", "Priority", FieldType.SINGLE_SELECT)
        mapper.add_mapping("Project", "Project", FieldType.SINGLE_SELECT)
        mapper.add_mapping("Labels", "Labels", FieldType.MULTI_SELECT)
        mapper.add_mapping("Created", "Created date", FieldType.DATE)
        mapper.add_mapping("Updated", "Updated date", FieldType.DATE)
        mapper.add_mapping("Description", "Description", FieldType.TEXT)

        return mapper
