from datetime import date

from life_index.models import Chunk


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