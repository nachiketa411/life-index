from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class Document:
    """One Markdown file: its metadata plus the text to search."""

    id: str
    title: str
    category: str
    date: date
    source: str  # path relative to the data folder, such as "projects/job-scheduler.md"
    body: str
    valid_until: date | None = None
    sensitivity: str | None = None
    tags: list[str] = field(default_factory=list)