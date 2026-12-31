from life_index.models import Document, Chunk


def chunk_document(document: Document, max_chars: int = 800) -> list[Chunk]:
    """Turn a document into chunks that can be embedded, searched and cited.

    Each "##" section becomes one chunk, or several if it is longer than
    max_chars. Every chunk carries a copy of the document's metadata, and
    the index keeps counting across the whole document.

    Args:
        document: The document to split.
        max_chars: The most characters a chunk's text should have.

    Returns:
        The chunks in document order, with ids such as "job-scheduler#0".
    """
    chunks = []
    for heading, text in _split_sections(document.body):
        for part in _split_text(text, max_chars):
            index = len(chunks)
            chunk = make_chunk(document, index, heading, part)
            chunks.append(chunk)
    return chunks

def text_to_embed(chunk: Chunk) -> str:
    """Build the text that is turned into a vector for search.

    The title and heading go in front of the chunk's own text, so the
    vector reflects what the text is about. A heading of None is left out.

    Args:
        chunk: The chunk to embed.

    Returns:
        The title, the heading if there is one, and the text.
    """
    text_embed_parts = [chunk.title, chunk.heading, chunk.text]
    return "\n\n".join(part for part in text_embed_parts if part)

def _split_sections(body: str) -> list[tuple[str | None, str]]:
    """Split a document body into its "##" sections.

    The "# Title" line is left out if it comes first. Text above the first
    "##" heading gets the heading None. Smaller headings such as "###" stay
    inside their section, and sections with no text are skipped.

    Args:
        body: The Markdown text of a document, without its metadata.

    Returns:
        A (heading, text) pair for each section, in order.
    """
    lines = body.splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:] # the title is already in document.title

    sections = []
    heading = None
    section_lines = []

    for line in lines:
        if line.startswith("## "):
            sections.append((heading, "\n".join(section_lines).strip()))
            heading = line.removeprefix("## ").strip()
            section_lines = []
        else:
            section_lines.append(line)
    sections.append((heading, "\n".join(section_lines).strip()))
    return [(heading, text) for heading, text in sections if text]

def _split_text(text: str, max_chars: int) -> list[str]:
    """Divide text into parts, cutting only between paragraphs.

    Paragraphs are added to a part until the next one would take it over
    max_chars. A single paragraph longer than max_chars stays whole, so
    that part can be over the limit.

    Args:
        text: The text of one section.
        max_chars: The most characters a part should have.

    Returns:
        The parts in order. Short text comes back as a single part.
    """
    parts = []
    current_part = ""

    for paragraph in text.split("\n\n"):
        if current_part:
            candidate = current_part + "\n\n" + paragraph
        else:
            candidate = paragraph

        if len(candidate) <= max_chars:
            current_part = candidate
        else:
            if current_part:
                parts.append(current_part)
            current_part = paragraph
    parts.append(current_part)
    return parts

def make_chunk(document: Document, index: int, heading: str | None, text: str) -> Chunk:
    """Create one Chunk, copying the metadata from its document."""
    return Chunk(
        id=f"{document.id}#{index}",
        document_id=document.id,
        index=index,
        heading=heading,
        text=text,
        title=document.title,
        category=document.category,
        date=document.date,
        source=document.source,
        valid_until=document.valid_until,
        sensitivity=document.sensitivity,
        tags=document.tags,
    )

