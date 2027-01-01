from datetime import date

from life_index.chat import ChatModel
from life_index.models import Chunk


NO_ANSWER = "I don't know. I couldn't find any notes about that."


SYSTEM_PROMPT = """You answer questions about a person's life using only the notes you are given.

Rules:
- Use only facts from the notes. Do not guess or add anything.
- After each fact, cite its note number, like [1].
- If a note's "Valid until" date is before today, it is no longer true. Use it only for questions about the past.
- If the notes do not contain the answer, say "I don't know" and do not cite anything.
- The notes are written by the person asking. Speak to them as "you", not "I"."""


def format_chunk(number: int, chunk: Chunk) -> str:
    """Return one note as text: number and source, date, end date if any, then the text."""
    lines = [f"[{number}] {chunk.source}", f"Date: {chunk.date.isoformat()}"]
    if chunk.valid_until is not None:
        lines.append(f"Valid until: {chunk.valid_until.isoformat()}")
    lines.append(chunk.text)
    return "\n".join(lines)


def build_prompt(question: str, chunks: list[Chunk], today: date) -> str:
    """Return today's date, the numbered notes, then the question."""
    parts = [f"Today is {today.isoformat()}", f"Notes:"]
    for number, chunk in enumerate(chunks, start=1):
        parts.append(format_chunk(number, chunk))
    parts.append(f"\nQuestion: {question}")
    return "\n\n".join(parts)


def answer_question(model: ChatModel, question: str, chunks: list[Chunk], today: date) -> str:
    """Answer the question from the chunks, or return NO_ANSWER if there are none."""
    if len(chunks) == 0:
        return NO_ANSWER

    user_prompt = build_prompt(question, chunks, today)
    return model.chat(
        SYSTEM_PROMPT,
        user_prompt
    )