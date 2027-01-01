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

@dataclass(frozen=True)
class Chunk:
    """One section of a Document: the unit you embed, search and cite."""

    id: str  # "<document id>#<index>", such as "job-scheduler#1"
    document_id: str  # lets the indexer replace all of a file's chunks at once
    index: int  # position in the document, starting at 0
    heading: str | None  # None for text above the first "##" heading
    text: str  # the section's text, without its heading line

    # Copied from the Document, so a chunk can be filtered and cited on its own.
    title: str
    category: str
    date: date
    source: str
    valid_until: date | None = None
    sensitivity: str | None = None
    tags: list[str] = field(default_factory=list)

@dataclass(frozen=True)
class SearchResult:
    chunk: Chunk
    score: float  # cosine similarity: higher means closer in meaning