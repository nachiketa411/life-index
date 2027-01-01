import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

from life_index.chunker import chunk_document
from life_index.loader import load_documents
from life_index.store import create_collection, add_chunks, search


load_dotenv()

MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME")
COLLECTION_PREFIX = os.getenv("QDRANT_COLLECTION_PREFIX")
QDRANT_HOST_URL = os.getenv("QDRANT_CLIENT_HOST_URL")
QDRANT_RESP_LIMIT = int(os.getenv("QDRANT_RESPONSE_LIMIT", 3))

folder = Path(sys.argv[1])
short_model_name = MODEL_NAME.split("/")[-1]
collection = f"{COLLECTION_PREFIX}_{folder.name}_{short_model_name}"

client = QdrantClient(url=QDRANT_HOST_URL)
model = SentenceTransformer(MODEL_NAME)

chunks = []
for document in load_documents(folder):
    chunks.extend(chunk_document(document))

if client.collection_exists(collection):
    client.delete_collection(collection)

create_collection(client, collection, model)
add_chunks(client, collection, model, chunks)
print(f"Stored {len(chunks)} chunks in {collection}")

while question := input("\n Ask (or press Enter to stop): ").strip():
    for result in search(client, collection, model, question, limit=QDRANT_RESP_LIMIT):
        chunk = result.chunk
        print(f"\n{result.score:.2f}  {chunk.source} > {chunk.heading}")
        print(chunk.text[:200])