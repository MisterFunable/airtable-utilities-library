import pytest

from airtable_utils.sync import CSVUploader, FieldMapper, FieldType


@pytest.mark.parametrize("type_, value, expected", [
    (FieldType.NUMBER, "3", 3),
    (FieldType.NUMBER, "3.5", 3.5),
    (FieldType.NUMBER, "x", None),
    (FieldType.CHECKBOX, "Yes", True),
    (FieldType.CHECKBOX, "no", False),
    (FieldType.MULTI_SELECT, "a, b", ["a", "b"]),
    (FieldType.DATE, "31/01/2026", "2026-01-31"),
    (FieldType.TEXT, "  hi ", "hi"),
    (FieldType.TEXT, "  ", None),
])
def test_field_types(type_, value, expected):
    row = FieldMapper().add_mapping("a", "A", type_).map_row({"a": value})
    assert row == ({} if expected is None else {"A": expected})


@pytest.fixture
def upload(airtable, make, tmp_path):
    path = tmp_path / "in.csv"
    path.write_text("email,name\na@x,Ann\nb@x,Bob\n,\n", encoding="utf-8")
    airtable.add("People", {"Email": "a@x"})
    mapper = FieldMapper().add_mappings({"email": "Email", "name": "Name"})
    uploader = make(CSVUploader, "People", mapper=mapper)
    return lambda **kw: uploader.upload(str(path), unique_field="Email", **kw)


def test_upload_fills_blanks_creates_and_skips(airtable, upload):
    assert upload() == {"total": 3, "created": 1, "updated": 1, "skipped": 1}
    assert [r["fields"] for r in airtable.tables["People"]] == [
        {"Email": "a@x", "Name": "Ann"}, {"Email": "b@x", "Name": "Bob"}]
    assert upload()["skipped"] == 3


def test_upload_dry_run(airtable, upload):
    upload(dry_run=True)
    assert airtable.tables["People"] == [{"id": "People1", "fields": {"Email": "a@x"}}]


def test_upload_rows(airtable, make):
    uploader = make(CSVUploader, "People")
    rows = [{"Email": "a@x"}, {}]
    assert uploader.upload_rows(rows, dry_run=True)["created"] == 1
    assert "People" not in airtable.tables
    uploader.upload_rows(rows, unique_field="Email")
    uploader.upload_rows(rows, unique_field="Email")
    assert len(airtable.tables["People"]) == 1
