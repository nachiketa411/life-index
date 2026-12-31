from datetime import date
from pathlib import Path

import pytest
import yaml

from life_index.chunker import chunk_document, text_to_embed
from life_index.loader import load_document, load_documents
from life_index.models import Document

ROOT = Path(__file__).parent.parent
SAMPLE = ROOT / "data" / "sample"


def make(body: str) -> Document:
    return Document(
        id="note",
        title="A note",
        category="projects",
        date=date(2026, 1, 2),
        source="projects/note.md",
        body=body,
        valid_until=date(2026, 6, 30),
        sensitivity="personal",
        tags=["python"],
    )


@pytest.fixture
def scheduler():
    return load_document(SAMPLE / "projects" / "job-scheduler.md", SAMPLE)


# Step 1: split on headings


def test_makes_one_chunk_per_section(scheduler):
    headings = [c.heading for c in chunk_document(scheduler)]
    assert headings == [None, "Why Cassandra", "How Redis is used", "What went wrong"]


def test_text_leaves_out_the_title_and_heading_lines(scheduler):
    intro, cassandra, *_ = chunk_document(scheduler)
    assert intro.text.startswith("I built a job scheduler")
    assert cassandra.text.startswith("I chose Cassandra because")


def test_document_without_sections_is_one_chunk():
    chunks = chunk_document(make("# A note\n\nJust one paragraph."))
    assert [(c.heading, c.text) for c in chunks] == [(None, "Just one paragraph.")]


def test_skips_sections_with_no_text():
    chunks = chunk_document(make("# A note\n\n## Empty\n\n## Full\n\nSome text."))
    assert [(c.heading, c.text) for c in chunks] == [("Full", "Some text.")]


def test_smaller_headings_stay_inside_their_section():
    chunks = chunk_document(make("# A note\n\n## Lessons\n\n### First\n\nOne.\n\n### Second\n\nTwo."))
    assert len(chunks) == 1
    assert "### Second" in chunks[0].text


# Step 2: ids and metadata


def test_ids_come_from_the_document_id_and_position(scheduler):
    chunks = chunk_document(scheduler)
    assert [c.id for c in chunks] == [f"job-scheduler#{i}" for i in range(4)]
    assert [c.index for c in chunks] == [0, 1, 2, 3]
    assert {c.document_id for c in chunks} == {"job-scheduler"}


def test_every_chunk_carries_the_document_metadata():
    document = make("# A note\n\nIntro.\n\n## More\n\nSome text.")
    chunks = chunk_document(document)
    assert len(chunks) == 2
    for chunk in chunks:
        for name in ("title", "category", "date", "source", "valid_until", "sensitivity", "tags"):
            assert getattr(chunk, name) == getattr(document, name), name


# Step 3: the text to embed


def test_text_to_embed_adds_the_title_and_heading(scheduler):
    text = text_to_embed(chunk_document(scheduler)[1])
    assert "Distributed job scheduler" in text
    assert "Why Cassandra" in text
    assert "I chose Cassandra because" in text


def test_text_to_embed_without_a_heading(scheduler):
    text = text_to_embed(chunk_document(scheduler)[0])
    assert "Distributed job scheduler" in text
    assert "None" not in text


def test_text_to_embed_separates_the_pieces(scheduler):
    text = text_to_embed(chunk_document(scheduler)[1])
    assert text.startswith("Distributed job scheduler\n\nWhy Cassandra\n\nI chose Cassandra")


# Step 4: long sections


def test_divides_a_long_section_between_paragraphs():
    paragraphs = [f"Paragraph {i} " + "x" * 80 for i in range(6)]
    chunks = chunk_document(make("## Long\n\n" + "\n\n".join(paragraphs)), max_chars=200)
    assert len(chunks) == 3
    assert all(len(c.text) <= 200 for c in chunks)
    assert {c.heading for c in chunks} == {"Long"}
    assert [c.id for c in chunks] == ["note#0", "note#1", "note#2"]
    assert "\n\n".join(c.text for c in chunks) == "\n\n".join(paragraphs)


def test_keeps_one_long_paragraph_whole():
    long = "x" * 300
    chunks = chunk_document(make(f"## Long\n\nShort.\n\n{long}\n\nShort again."), max_chars=200)
    assert [c.text for c in chunks] == ["Short.", long, "Short again."]


# The whole sample


def test_every_test_question_has_its_evidence_in_a_chunk():
    chunks = [c for d in load_documents(SAMPLE) for c in chunk_document(d)]
    assert len({c.id for c in chunks}) == len(chunks)

    questions = yaml.safe_load((ROOT / "eval" / "questions.yaml").read_text(encoding="utf-8"))
    for question in questions["questions"]:
        for wanted in question["sources"]:
            assert any(
                c.source == wanted["file"] and wanted["evidence"] in c.text for c in chunks
            ), f"{question['id']}: {wanted['evidence']}"