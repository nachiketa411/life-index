"""Answer questions from the indexed notes."""

import os
from datetime import date

from dotenv import load_dotenv
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

from life_index.chat import OllamaChat
from life_index.generator import answer_question
from life_index.store import search

load_dotenv()

client = QdrantClient(url=os.environ["QDRANT_CLIENT_HOST_URL"])
embedding_model = SentenceTransformer(os.environ["EMBEDDING_MODEL_NAME"])
chat_model = OllamaChat(os.environ["CHAT_MODEL_NAME"])
collection = os.environ["QDRANT_COLLECTION_NAME"]

while question := input("\nAsk (or press Enter to stop): ").strip():
    results = search(client, collection, embedding_model, question, limit=5)
    chunks = [result.chunk for result in results]

    print("\n" + answer_question(chat_model, question, chunks, date.today()))
    print("\nNotes used:")
    for number, chunk in enumerate(chunks, start=1):
        print(f"  [{number}] {chunk.source} > {chunk.heading or chunk.title}")