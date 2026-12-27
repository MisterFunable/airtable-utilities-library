"""An in-memory stand-in for AirtableClient, so no test needs an account."""

import copy
from types import SimpleNamespace

import pytest

from airtable_utils.core import AirtableClient

CONFIG = SimpleNamespace(airtable_api_key="test", airtable_base_id="appTest")


class FakeAirtable:
    def __init__(self):
        self.tables = {}
        self.schemas = {}
        self.fail_updates = set()
        self.fail_reads = set()

    def add(self, table, *fields):
        rows = self.tables.setdefault(table, [])
        for f in fields:
            rows.append({"id": f"{table}{len(rows) + 1}", "fields": dict(f)})

    def ids(self, table):
        return [r["id"] for r in self.tables[table]]

    def fields(self, table, record_id):
        return next(r["fields"] for r in self.tables[table] if r["id"] == record_id)

    # The AirtableClient methods the library uses
    def get_all_records(self, table_name, formula=None, fields=None):
        if fields and (table_name, fields[0]) in self.fail_reads:
            raise RuntimeError("cannot read")
        return copy.deepcopy(self.tables.get(table_name, []))

    def create_record(self, table_name, fields, typecast=True):
        self.add(table_name, fields)
        return self.tables[table_name][-1]

    def update_record(self, table_name, record_id, fields, typecast=True):
        if record_id in self.fail_updates:
            raise RuntimeError("cannot update")
        self.fields(table_name, record_id).update(fields)

    def delete_record(self, table_name, record_id):
        self.tables[table_name] = [
            r for r in self.tables[table_name] if r["id"] != record_id
        ]

    def find_record_by_field(self, table_name, field_name, field_value):
        for r in self.get_all_records(table_name):
            if r["fields"].get(field_name) == field_value:
                return r
        return None

    upsert_record = AirtableClient.upsert_record
    get_table_schema = AirtableClient.get_table_schema

    def list_tables(self):
        return list(self.schemas or self.tables)

    def get_table(self, table_name):
        return SimpleNamespace(schema=lambda: self.schemas[table_name])


def field(name, type="singleLineText", **options):
    return SimpleNamespace(
        id="fld" + name, name=name, type=type, options=SimpleNamespace(**options)
    )


def schema(name, *fields):
    return SimpleNamespace(id="tbl" + name, name=name, fields=list(fields), views=[])


@pytest.fixture
def airtable():
    return FakeAirtable()


@pytest.fixture
def make(airtable):
    """Build a library class that talks to the fake base."""

    def _make(cls, *args, **kwargs):
        obj = cls(*args, config=CONFIG, **kwargs)
        obj.airtable = airtable
        return obj

    return _make
