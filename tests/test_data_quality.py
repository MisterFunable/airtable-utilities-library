from airtable_utils.data_quality.bidirectional_link import BidirectionalLinker
from airtable_utils.data_quality.deduplication import Deduplicator
from airtable_utils.data_quality.field_processor import FieldProcessor
from airtable_utils.data_quality.text_to_linked import TextToLinkedConverter


def dedup_base(airtable, make):
    airtable.add("People", {"Email": "a@x"}, {"Email": "a@x "}, {"Email": "b@x"}, {})
    airtable.add("Projects", {"Who": ["People2", "People3", "People1"]}, {"Who": ["People3"]})
    return make(Deduplicator, "People", unique_field="Email").add_linked_table("Projects", "Who")


def test_dedup_dry_run_changes_nothing(airtable, make):
    stats = dedup_base(airtable, make).run(dry_run=True)
    assert stats == {"duplicate_groups": 1, "links_updated": 1, "records_deleted": 1}
    assert len(airtable.tables["People"]) == 4
    assert airtable.fields("Projects", "Projects1")["Who"] == ["People2", "People3", "People1"]


def test_dedup_moves_links_then_deletes(airtable, make):
    dedup_base(airtable, make).run(dry_run=False)
    assert airtable.ids("People") == ["People1", "People3", "People4"]
    assert airtable.fields("Projects", "Projects1")["Who"] == ["People1", "People3"]


def test_dedup_keeps_a_duplicate_whose_link_could_not_move(airtable, make):
    dedup = dedup_base(airtable, make)
    airtable.fail_updates.add("Projects1")
    stats = dedup.run(dry_run=False)
    assert "People2" in airtable.ids("People")
    assert stats["records_deleted"] == 0 and stats["links_updated"] == 0


def converter(make):
    return make(TextToLinkedConverter, source_table="Epics", linked_table="Tickets",
                text_field="Text", linked_field="Links", linked_primary_field="Key")


def test_text_to_linked_keeps_existing_links(airtable, make):
    airtable.add("Tickets", {"Key": "A"}, {"Key": "B"})
    airtable.add("Epics", {"Text": "B, C", "Links": ["Tickets1"]})
    stats = converter(make).run()
    assert airtable.fields("Epics", "Epics1")["Links"] == ["Tickets1", "Tickets2", "Tickets3"]
    assert stats["created"] == 1
    assert converter(make).run()["linked"] == 0


def test_text_to_linked_dry_run(airtable, make):
    airtable.add("Epics", {"Text": "A"})
    converter(make).run(dry_run=True)
    assert "Tickets" not in airtable.tables
    assert "Links" not in airtable.fields("Epics", "Epics1")


def test_bidirectional_links(airtable, make):
    airtable.add("T", {"Rel": ["T2"]}, {}, {"Rel": ["elsewhere"]})
    linker = make(BidirectionalLinker, "T", "Rel")
    assert linker.run(dry_run=True)["updated"] == 1
    assert airtable.fields("T", "T2") == {}
    linker.run()
    assert airtable.fields("T", "T2")["Rel"] == ["T1"]
    assert linker.run()["updated"] == 0


def test_field_processor(airtable, make):
    airtable.add("T", {"In": "a\nb"}, {"In": "c", "Out": ["kept"]}, {})
    stats = make(FieldProcessor, "T").add_text_to_multiselect("In", "Out").run()
    assert airtable.fields("T", "T1")["Out"] == ["a", "b"]
    assert airtable.fields("T", "T2")["Out"] == ["kept"]
    assert stats == {"total": 3, "updated": 1, "skipped": 2}
