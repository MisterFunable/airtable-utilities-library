import pytest

from airtable_utils.core import AirtableClient, format_date, get_env_var, parse_multi_value
from airtable_utils.core.utils import batch_list, safe_get, sanitize_text


@pytest.mark.parametrize("value, expected", [
    ("2026-01-31", "2026-01-31"),
    ("2026-01-31 10:20:30", "2026-01-31"),
    ("31/01/2026", "2026-01-31"),
    ("01/31/2026", "2026-01-31"),
    ("not a date", None),
    ("", None),
])
def test_format_date(value, expected):
    assert format_date(value) == expected


def test_parse_multi_value():
    assert parse_multi_value("a, b\nc,,") == ["a", "b", "c"]
    assert parse_multi_value("") == []


def test_small_helpers():
    assert batch_list([1, 2, 3], 2) == [[1, 2], [3]]
    assert safe_get({"a": {"b": 1}}, "a", "b") == 1
    assert safe_get({"a": 1}, "a", "b", default="x") == "x"
    assert sanitize_text("“hi” – ok…") == '"hi" - ok...'


def test_missing_env_var(monkeypatch):
    monkeypatch.delenv("NOPE", raising=False)
    with pytest.raises(EnvironmentError):
        get_env_var("NOPE")
    assert get_env_var("NOPE", required=False, default="d") == "d"


@pytest.mark.parametrize("value, formula", [
    ("Ann", "{Name} = 'Ann'"),
    ("O'Brien", r"{Name} = 'O\'Brien'"),
    ("a\\", r"{Name} = 'a\\'"),
])
def test_find_record_escapes_the_value(monkeypatch, value, formula):
    client = AirtableClient("test", "appTest")
    seen = {}
    monkeypatch.setattr(client, "get_all_records",
                        lambda table, formula: seen.update(formula=formula) or [])
    assert client.find_record_by_field("People", "Name", value) is None
    assert seen["formula"] == formula
