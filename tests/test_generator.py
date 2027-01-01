from datetime import date

from life_index.generator import build_prompt, format_chunk, answer_question, SYSTEM_PROMPT, NO_ANSWER
from life_index.models import Chunk


def make_chunk(text, valid_until=None):
    return Chunk(
        id="note#0",
        document_id="note",
        index=0,
        heading=None,
        text=text,
        title="A note",
        category="personal",
        date=date(2026, 1, 2),
        source="personal/note.md",
        valid_until=valid_until,
        sensitivity=None,
        tags=[],
    )


def test_format_chunk_shows_number_source_date_and_text():
    assert format_chunk(1, make_chunk("I live in Portland.")) == (
        "[1] personal/note.md\nDate: 2026-01-02\nI live in Portland."
    )


def test_format_chunk_shows_when_a_note_expired():
    text = format_chunk(2, make_chunk("I live in Denver.", date(2026, 8, 31)))
    assert "Valid until: 2026-08-31" in text


def test_build_prompt_numbers_the_notes_and_ends_with_the_question():
    chunks = [make_chunk("First."), make_chunk("Second.")]
    prompt = build_prompt("Where do I live?", chunks, date(2026, 12, 30))
    assert "Today is 2026-12-30" in prompt
    assert prompt.index("[1]") < prompt.index("[2]")
    assert prompt.endswith("Question: Where do I live?")


def test_build_prompt_puts_a_blank_line_between_notes():
    chunks = [make_chunk("First."), make_chunk("Second.")]
    prompt = build_prompt("Where do I live?", chunks, date(2026, 12, 30))
    assert "First.\n\n[2]" in prompt


class FakeChat:
    def __init__(self):
        self.calls = []

    def chat(self, system, prompt):
        self.calls.append((system, prompt))
        return "Portland [1]"


def test_answer_question_sends_the_rules_and_the_prompt():
    model = FakeChat()
    chunks = [make_chunk("I live in Portland.")]
    today = date(2026, 12, 30)

    assert answer_question(model, "Where do I live?", chunks, today) == "Portland [1]"
    assert model.calls == [(SYSTEM_PROMPT, build_prompt("Where do I live?", chunks, today))]


def test_answer_question_does_not_call_the_model_without_notes():
    model = FakeChat()
    assert answer_question(model, "Where do I live?", [], date(2026, 12, 30)) == NO_ANSWER
    assert model.calls == []