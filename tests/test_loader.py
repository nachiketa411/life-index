from datetime import date
from pathlib import Path

import pytest

from life_index.loader import load_document, load_documents

SAMPLE = Path(__file__).parent.parent / "data" / "sample"

VALID = """---
id: note
title: A note
category: projects
date: 2026-01-02
---
# A note

Some text.
"""


def write(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_reads_the_metadata():
    doc = load_document(SAMPLE / "projects" / "job-scheduler.md", SAMPLE)
    assert doc.id == "job-scheduler"
    assert doc.title == "Distributed job scheduler"
    assert doc.category == "projects"
    assert doc.date == date(2025, 11, 15)
    assert "cassandra" in doc.tags


def test_body_has_the_text_but_not_the_metadata():
    doc = load_document(SAMPLE / "projects" / "job-scheduler.md", SAMPLE)
    assert doc.body.startswith("# Distributed job scheduler")
    assert "category:" not in doc.body


def test_source_is_relative_and_uses_forward_slashes():
    doc = load_document(SAMPLE / "projects" / "job-scheduler.md", SAMPLE)
    assert doc.source == "projects/job-scheduler.md"


def test_optional_fields_have_defaults(tmp_path):
    doc = load_document(write(tmp_path, "note.md", VALID), tmp_path)
    assert doc.valid_until is None
    assert doc.tags == []


def test_reads_valid_until():
    doc = load_document(SAMPLE / "personal" / "about-me-2024.md", SAMPLE)
    assert doc.valid_until == date(2026, 8, 31)


def test_keeps_a_horizontal_rule_in_the_body(tmp_path):
    path = write(tmp_path, "note.md", VALID + "\n---\n\nAfter the rule.\n")
    assert "After the rule." in load_document(path, tmp_path).body


def test_missing_metadata_names_the_file(tmp_path):
    path = write(tmp_path, "plain.md", "# No metadata here\n")
    with pytest.raises(ValueError, match="plain.md"):
        load_document(path, tmp_path)


def test_keeps_dashes_inside_a_title(tmp_path):
    text = VALID.replace("title: A note", "title: Amazon --- year one")
    doc = load_document(write(tmp_path, "note.md", text), tmp_path)
    assert doc.title == "Amazon --- year one"
    assert doc.body.startswith("# A note")


@pytest.mark.parametrize("name", ["id", "title", "category", "date"])
def test_missing_required_field_names_the_file_and_field(tmp_path, name):
    text = "\n".join(x for x in VALID.split("\n") if not x.startswith(f"{name}:"))
    path = write(tmp_path, "broken.md", text)
    with pytest.raises(ValueError) as error:
        load_document(path, tmp_path)
    assert "broken.md" in str(error.value)
    assert name in str(error.value).replace("broken.md", "")


def test_loads_the_whole_sample_folder_in_order():
    docs = load_documents(SAMPLE)
    assert len(docs) == 10
    assert [d.source for d in docs] == sorted(d.source for d in docs)


def test_rejects_duplicate_ids(tmp_path):
    write(tmp_path, "a.md", VALID)
    write(tmp_path, "b.md", VALID)
    with pytest.raises(ValueError, match="note"):
        load_documents(tmp_path)
