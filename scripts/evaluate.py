import os
from pathlib import Path

import yaml
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

from life_index.models import SearchResult
from life_index.store import search


load_dotenv()

MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME")
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION_NAME", "RANDOM_COLLECTION_NAME")
EVAL_RESP_LIMIT = int(os.getenv("QDRANT_EVAL_RESPONSE_LIMIT", 5))
QDRANT_HOST_URL = os.getenv("QDRANT_CLIENT_HOST_URL")


def evidence_rank(results: list[SearchResult], source: dict) -> int | None:
    """Return the position of the first result with the evidence (1 is best), or None."""
    for i, result in enumerate(results, start=1):
        res_source = result.chunk.source
        res_text = result.chunk.text
        if res_source == source["file"] and source["evidence"] in res_text:
            return i
    return None


client = QdrantClient(url=QDRANT_HOST_URL)
model = SentenceTransformer(MODEL_NAME)
data = yaml.safe_load(Path("eval/questions.yaml").read_text(encoding="utf-8"))

passed = 0
total = 0
evidence_passed = 0
evidence_total = 0

for question in data["questions"]:
    if not question["sources"]:
        continue
    total += 1

    results = search(
        client=client,
        name=COLLECTION_NAME,
        model=model,
        question=question["question"],
        limit=100,
        date_from=question.get("date_from"),
        date_to=question.get("date_to"),
    )
    missing = []

    for source in question["sources"]:
        evidence_total +=1
        rank = evidence_rank(results, source)  # 2. use the rank
        print(f"     rank {rank}: {source['evidence']}")
        if rank is None or rank > EVAL_RESP_LIMIT:
            missing.append(source["evidence"])
        else:
            evidence_passed += 1

    if missing:
        print(f"MISS {question['id']}: {missing}")
    else:
        passed += 1
        print(f"OK  {question['id']}")

print(f"\nFound all the evidence for {passed} of {total} questions")
print(f"Recall@{EVAL_RESP_LIMIT}: {evidence_passed} of {evidence_total} pieces of evidence")