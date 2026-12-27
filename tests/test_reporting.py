import csv

import pytest

from airtable_utils.reporting.link_analyzer import LinkAnalyzer
from airtable_utils.reporting.migration_plan_generator import MigrationPlanGenerator
from airtable_utils.reporting.schema_inspector import SchemaInspector
from airtable_utils.reporting.table_documenter import TableDocumenter
from airtable_utils.reporting.table_stats import TableStats

from conftest import field, schema


def link(name, target):
    return field(name, "multipleRecordLinks", linked_table_id="tbl" + target,
                 is_reversed=False, prefers_single_record_link=False)


@pytest.fixture(autouse=True)
def base(airtable, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    airtable.schemas = {
        "People": schema("People", field("Name"), field("Phone")),
        "Projects": schema("Projects", field("Name"), link("Owner", "People"), link("Lead", "People")),
    }
    airtable.add("People", {"Name": "Ann"})
    airtable.add("Projects", {"Name": "X", "Owner": ["People1"],
                              "Files": [{"url": "u"}, {"url": "v"}]})


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_migration_plan(make, tmp_path):
    plan = make(MigrationPlanGenerator, source_table="People", target_table="Projects")
    plan.analyze()
    assert plan.missing_fields == ["Phone"] and plan.common_fields == ["Name"]
    assert (plan.source_count, plan.target_count) == (1, 1)
    text = open(plan.generate_plan(str(tmp_path / "plan.md")), encoding="utf-8").read()
    assert "- `Phone`" in text


def test_link_analyzer(make, tmp_path):
    analyzer = make(LinkAnalyzer)
    result = analyzer.analyze()
    assert result["duplicates"][0]["duplicate_fields"] == ["Owner", "Lead"]
    assert result["duplicates"][0]["target_table"] == "People"
    assert [u["field_name"] for u in result["unused"]] == ["Lead"]
    usage, _, _ = analyzer.save_report(str(tmp_path / "links"))
    assert len(rows(usage)) == 2


def test_link_analyzer_survives_an_unreadable_field(airtable, make, tmp_path, capsys):
    airtable.fail_reads.add(("Projects", "Lead"))
    analyzer = make(LinkAnalyzer)
    analyzer.analyze()
    analyzer.save_report(str(tmp_path / "links"))
    analyzer.print_issues()
    assert "Lead" in capsys.readouterr().out


def test_schema_inspector(make, tmp_path):
    inspector = make(SchemaInspector)
    assert len(rows(inspector.save_csv(str(tmp_path / "s")))) == 5
    assert rows(tmp_path / "s_links.csv")[0]["Target Table"] == "People"


def test_table_stats(make, tmp_path):
    total = rows(make(TableStats).save_csv(str(tmp_path / "u.csv")))[-1]
    assert (total["Records"], total["Attachments"]) == ("2", "2")


def test_table_documenter_reads_the_schema(make):
    info = make(TableDocumenter)._fetch_table_schema("Projects")
    assert [f["name"] for f in info["fields"]] == ["Name", "Owner", "Lead"]
