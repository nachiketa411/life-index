import sys
from pathlib import Path

from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

from life_index.chunker import chunk_document
from life_index.loader import load_documents
from life_index.store import create_collection, add_chunks, search

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

folder = Path(sys.argv[1])
short_model_name = MODEL_NAME.split("/")[-1]
collection = f"life_index_{folder.name}_{short_model_name}"

client = QdrantClient(url="http://localhost:6333")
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
    for result in search(client, collection, model, question, limit=3):
        chunk = result.chunk
        print(f"\n{result.score:.2f}  {chunk.source} > {chunk.heading}")
        print(chunk.text[:200])