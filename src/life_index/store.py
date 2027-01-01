import uuid
from dataclasses import asdict
from datetime import date

from qdrant_client import QdrantClient
from qdrant_client.models import (
    DatetimeRange,
    Distance,
    FieldCondition,
    Filter,
    PointStruct,
    VectorParams,
)

from life_index.chunker import text_to_embed
from life_index.embeddings import EmbeddingModel
from life_index.models import Chunk, SearchResult


def embed_texts(model: EmbeddingModel, texts: list[str]) -> list[list[float]]:
    """Return one vector per text, as plain lists of floats."""
    return model.encode(texts).tolist()


def point_id(chunk_id: str) -> str:
    """Return a UUID that is always the same for the same chunk id."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_id))


def to_payload(chunk: Chunk) -> dict:
    """Return the chunk as a dict, with its dates as text."""
    payload = asdict(chunk)
    payload["date"] = chunk.date.isoformat()
    if chunk.valid_until is not None:
        payload["valid_until"] = chunk.valid_until.isoformat()
    return payload


def from_payload(payload: dict) -> Chunk:
    """Rebuild the Chunk that to_payload was given."""
    values = dict(payload)
    values["date"] = date.fromisoformat(values["date"])
    if values["valid_until"] is not None:
        values["valid_until"] = date.fromisoformat(values["valid_until"])
    return Chunk(**values)


def build_date_filter(date_from: date | None, date_to: date | None) -> Filter | None:
    """Return a filter for chunks dated in this period, both days included."""
    if date_from is None and date_to is None:  # 1. no dates given: nothing to filter
        return None
    return Filter(
        must=[
            FieldCondition(
                key="date",  # 2. which payload field?
                range=DatetimeRange(gte=date_from, lte=date_to),  # 3. from and to
            )
        ]
    )


def create_collection(client: QdrantClient, name: str, model: EmbeddingModel) -> None:
    """Create the collection, or do nothing if it already exists."""
    if client.collection_exists(collection_name=name):
        return
    client.create_collection(
        collection_name=name,
        vectors_config=VectorParams(
            size=model.get_embedding_dimension(),
            distance=Distance.COSINE
        )
    )


def add_chunks(client: QdrantClient, name: str, model: EmbeddingModel, chunks: list[Chunk]) -> None:
    """Embed the chunks and store each one as a point."""
    if len(chunks) == 0:
        return

    texts = []
    for chunk in chunks:
        texts.append(text_to_embed(chunk))
    embedding_vectors = embed_texts(model, texts)
    points = []
    # if the length of chunks and vectors ever differ, an error should be raised: strict=True
    for chunk, vector in zip(chunks, embedding_vectors, strict=True):
        point = PointStruct(
            id=point_id(chunk.id),
            vector=vector,
            payload=to_payload(chunk)
        )
        points.append(point)

    # API call to insert/update data points
    client.upsert(
        collection_name=name,
        points=points
    )


def search(
        client: QdrantClient,
        name: str,
        model: EmbeddingModel,
        question: str,
        limit: int = 5,
        date_from: date | None = None,
        date_to: date | None = None,
) -> list[SearchResult]:
    """Return the chunks closest in meaning to the question, the best first."""
    question_vector = embed_texts(model, [question])[0]

    # API call to search the closest data points and return top-{limit} results
    response = client.query_points(
        collection_name=name,
        query=question_vector,
        limit=limit,
        with_payload=True,
        query_filter=build_date_filter(date_from, date_to)
    )
    res = []
    for point in response.points:
        if point.payload is None:
            raise ValueError("Payload is missing in the VectorDB")
        search_res = SearchResult(
            chunk=from_payload(point.payload),
            score=point.score
        )
        res.append(search_res)
    return res
