import json
from dataclasses import replace
from datetime import date
from uuid import UUID

import numpy as np
import pytest
from qdrant_client import QdrantClient

from life_index.models import Chunk
from life_index.store import (
    add_chunks,
    create_collection,
    embed_texts,
    from_payload,
    point_id,
    search,
    to_payload,
)

WORDS = ["cassandra", "redis", "bread", "cello"]


class FakeModel:
    """Stands in for SentenceTransformer: each vector counts four known words."""

    def get_embedding_dimension(self):
        return len(WORDS)

    def encode(self, texts, **options):
        rows = []
        for text in texts:
            row = []
            for word in WORDS:
                row.append(text.lower().count(word) + 0.01)
            rows.append(row)
        return np.array(rows, dtype=np.float32)


def make_chunk(index, heading, text, valid_until=None):
    return Chunk(
        id=f"note#{index}",
        document_id="note",
        index=index,
        heading=heading,
        text=text,
        title="A note",
        category="projects",
        date=date(2026, 1, 2),
        source="projects/note.md",
        valid_until=valid_until,
        sensitivity="personal",
        tags=["python"],
    )


CHUNKS = [
    make_chunk(0, "Why Cassandra", "Most of the work is writes."),
    make_chunk(1, "Locks", "Redis holds a short lock."),
    make_chunk(2, "Baking", "I bake bread on Sundays.", valid_until=date(2026, 6, 30)),
]


@pytest.fixture
def model():
    return FakeModel()


@pytest.fixture
def client(model):
    client = QdrantClient(":memory:")
    create_collection(client, "test", model)
    return client


# Step 1


def test_embed_texts_returns_plain_lists(model):
    vectors = embed_texts(model, ["cassandra", "bread"])
    assert len(vectors) == 2
    assert isinstance(vectors, list)
    assert isinstance(vectors[0], list)
    assert isinstance(vectors[0][0], float)


# Step 2


def test_point_id_is_a_repeatable_uuid():
    UUID(point_id("note#0"))
    assert point_id("note#0") == point_id("note#0")
    assert point_id("note#0") != point_id("note#1")


def test_payload_can_be_written_as_json():
    payload = to_payload(CHUNKS[2])
    json.dumps(payload)
    assert payload["date"] == "2026-01-02"
    assert payload["valid_until"] == "2026-06-30"
    assert payload["document_id"] == "note"


def test_payload_turns_back_into_the_same_chunk():
    assert from_payload(to_payload(CHUNKS[0])) == CHUNKS[0]
    assert from_payload(to_payload(CHUNKS[2])) == CHUNKS[2]


# Step 3


def test_creating_the_collection_twice_keeps_its_chunks(client, model):
    add_chunks(client, "test", model, CHUNKS)
    create_collection(client, "test", model)
    assert client.count("test").count == 3


def test_adding_the_same_chunks_twice_makes_no_duplicates(client, model):
    add_chunks(client, "test", model, CHUNKS)
    add_chunks(client, "test", model, CHUNKS)
    assert client.count("test").count == 3


def test_adding_no_chunks_does_nothing(client, model):
    add_chunks(client, "test", model, [])
    assert client.count("test").count == 0


# Step 4


def test_search_returns_the_best_chunk_first(client, model):
    add_chunks(client, "test", model, CHUNKS)
    results = search(client, "test", model, "Do I bake bread?")
    assert results[0].chunk == CHUNKS[2]
    assert results[0].score > results[1].score


def test_search_also_uses_the_heading(client, model):
    add_chunks(client, "test", model, CHUNKS)
    results = search(client, "test", model, "Why did I pick Cassandra?")
    assert results[0].chunk == CHUNKS[0]


def test_search_respects_the_limit(client, model):
    add_chunks(client, "test", model, CHUNKS)
    assert len(search(client, "test", model, "redis", limit=2)) == 2


def test_search_keeps_only_chunks_inside_the_dates():
    client = QdrantClient(":memory:")
    model = FakeModel()
    create_collection(client, "dates", model)
    add_chunks(client, "dates", model, [
        replace(CHUNKS[0], date=date(2026, 9, 30)),
        replace(CHUNKS[1], date=date(2026, 10, 1)),
        replace(CHUNKS[2], date=date(2026, 10, 31)),
    ])

    results = search(
        client, "dates", model, "cassandra",
        date_from=date(2026, 10, 1), date_to=date(2026, 10, 31),
    )

    assert {r.chunk.id for r in results} == {"note#1", "note#2"}