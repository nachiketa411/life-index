from pathlib import Path

import yaml

from life_index.models import Document

REQUIRED_FIELDS = ["id", "title", "category", "date"]


def load_document(path, root: Path) -> Document:
    text = path.read_text(encoding="utf-8")

    if not text.startswith("---"):
        raise ValueError(f"Missing Metadata in {path}")

    parts = text.split("\n---\n", 1)
    if len(parts) != 2:
        raise ValueError(f"Unclosed Metadata in {path}")

    raw_metadata, body = parts
    raw_metadata.removeprefix("---")
    meta = yaml.safe_load(raw_metadata) or {}

    for field in REQUIRED_FIELDS:
        if meta.get(field) is None:
            raise ValueError(f"{path} is missing '{field}'")

    return Document(
        id=meta["id"],
        title=meta["title"],
        category=meta["category"],
        date=meta["date"],
        source=path.relative_to(root).as_posix(),
        body=body.strip(),
        valid_until=meta.get("valid_until"),
        sensitivity=meta.get("sensitivity"),
        tags=meta.get("tags") or []
    )

def load_documents(root) -> list[Document]:
    documents = []
    seen = {}
    for md_file in sorted(root.rglob("*.md")):
        document = load_document(md_file, root)
        if document.id in seen:
            raise ValueError(
                f"Duplicate id '{document.id}' in {seen[document.id]} and {document.source}"
            )
        seen[document.id] = document.source
        documents.append(document)
    return documents

