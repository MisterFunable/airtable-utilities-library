"""
Airtable API client wrapper.

Provides a simplified interface for common Airtable operations.
"""

from typing import Dict, List, Optional, Any
from pyairtable import Api


class AirtableClient:
    """
    Wrapper around the pyairtable API for common operations.

    Usage:
        client = AirtableClient(api_key, base_id)
        table = client.get_table("Projects")
        records = table.all()
    """

    def __init__(self, api_key: str, base_id: str):
        """
        Initialize the Airtable client.

        Args:
            api_key: Airtable API key
            base_id: Airtable base ID
        """
        self.api = Api(api_key)
        self.base_id = base_id
        self._base = None
        self._tables_cache: Dict[str, Any] = {}

    @property
    def base(self):
        """Get the base object, initializing lazily."""
        if self._base is None:
            self._base = self.api.base(self.base_id)
        return self._base

    def get_table(self, table_name: str):
        """
        Get a table object by name.

        Args:
            table_name: Name of the table

        Returns:
            pyairtable Table object
        """
        if table_name not in self._tables_cache:
            self._tables_cache[table_name] = self.base.table(table_name)
        return self._tables_cache[table_name]

    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """
        Get a table's fields.

        Args:
            table_name: Name of the table

        Returns:
            Dictionary with the table's id, name and fields (id, name, type)
        """
        schema = self.get_table(table_name).schema()
        return {
            "id": schema.id,
            "name": schema.name,
            "fields": [
                {"id": f.id, "name": f.name, "type": f.type} for f in schema.fields
            ],
        }

    def get_all_records(
        self,
        table_name: str,
        formula: Optional[str] = None,
        fields: Optional[List[str]] = None
    ) -> List[Dict]:
        """
        Fetch all records from a table.

        Args:
            table_name: Name of the table
            formula: Optional Airtable formula to filter records
            fields: Optional list of fields to return

        Returns:
            List of record dictionaries
        """
        table = self.get_table(table_name)
        kwargs = {}
        if formula:
            kwargs["formula"] = formula
        if fields:
            kwargs["fields"] = fields
        return table.all(**kwargs)

    def create_record(
        self,
        table_name: str,
        fields: Dict[str, Any],
        typecast: bool = True
    ) -> Dict:
        """
        Create a new record in a table.

        Args:
            table_name: Name of the table
            fields: Dictionary of field values
            typecast: If True, Airtable will try to cast values to correct types

        Returns:
            Created record dictionary
        """
        table = self.get_table(table_name)
        return table.create(fields, typecast=typecast)

    def update_record(
        self,
        table_name: str,
        record_id: str,
        fields: Dict[str, Any],
        typecast: bool = True
    ) -> Dict:
        """
        Update an existing record.

        Args:
            table_name: Name of the table
            record_id: Airtable record ID
            fields: Dictionary of fields to update
            typecast: If True, Airtable will try to cast values to correct types

        Returns:
            Updated record dictionary
        """
        table = self.get_table(table_name)
        return table.update(record_id, fields, typecast=typecast)

    def delete_record(self, table_name: str, record_id: str) -> Dict:
        """
        Delete a record from a table.

        Args:
            table_name: Name of the table
            record_id: Airtable record ID

        Returns:
            Deleted record info
        """
        table = self.get_table(table_name)
        return table.delete(record_id)

    def find_record_by_field(
        self,
        table_name: str,
        field_name: str,
        field_value: str
    ) -> Optional[Dict]:
        """
        Find a single record by field value.

        Args:
            table_name: Name of the table
            field_name: Name of the field to search
            field_value: Value to match

        Returns:
            Record dictionary if found, None otherwise
        """
        # Escape quotes, or a value such as O'Brien makes an invalid formula
        escaped = str(field_value).replace("\\", "\\\\").replace("'", "\\'")
        formula = f"{{{field_name}}} = '{escaped}'"
        records = self.get_all_records(table_name, formula=formula)
        return records[0] if records else None

    def upsert_record(
        self,
        table_name: str,
        unique_field: str,
        unique_value: str,
        fields: Dict[str, Any],
        typecast: bool = True
    ) -> Dict:
        """
        Update a record if it exists, otherwise create it.

        Args:
            table_name: Name of the table
            unique_field: Field to use for finding existing record
            unique_value: Value to match in unique field
            fields: Dictionary of field values
            typecast: If True, Airtable will try to cast values to correct types

        Returns:
            Created or updated record dictionary
        """
        existing = self.find_record_by_field(table_name, unique_field, unique_value)
        if existing:
            return self.update_record(table_name, existing["id"], fields, typecast)
        return self.create_record(table_name, fields, typecast)

    def list_tables(self) -> List[str]:
        """
        List all table names in the base.

        Returns:
            List of table names
        """
        tables = self.base.tables()
        return [t.name for t in tables]
