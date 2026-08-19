"""Embedding-based retrieval with ChromaDB (built-in ONNX embeddings)."""

from __future__ import annotations

from pathlib import Path

import chromadb
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

from src.data_loader import colleges_to_records, load_colleges

CHROMA_DIR = Path(__file__).resolve().parent.parent / ".chroma"
COLLECTION_NAME = "colleges"
EMBEDDING_MODEL = "onnx-all-MiniLM-L6-v2"


class CollegeRetriever:
    """Build and query a vector index over college records."""

    def __init__(self) -> None:
        self.embedding_fn = ONNXMiniLM_L6_V2()
        self.records = colleges_to_records(load_colleges())
        self.chroma = chromadb.PersistentClient(path=str(CHROMA_DIR))
        self.collection = self._get_or_create_collection()

    def _get_or_create_collection(self):
        existing = [c.name for c in self.chroma.list_collections()]
        if COLLECTION_NAME in existing:
            collection = self.chroma.get_collection(
                name=COLLECTION_NAME,
                embedding_function=self.embedding_fn,
            )
            if collection.count() == len(self.records):
                return collection
            self.chroma.delete_collection(COLLECTION_NAME)

        collection = self.chroma.create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
            embedding_function=self.embedding_fn,
        )

        ids = [record["college_id"] for record in self.records]
        documents = [record["retrieval_text"] for record in self.records]
        metadatas = [
            {
                "name": record["name"],
                "type": record["type"],
                "hostel_available": record["hostel_available"],
            }
            for record in self.records
        ]

        collection.add(ids=ids, documents=documents, metadatas=metadatas)
        return collection

    def retrieve(self, question: str, top_k: int = 8) -> list[dict]:
        """Return the most relevant college records for a question."""
        result = self.collection.query(
            query_texts=[question],
            n_results=min(top_k, len(self.records)),
        )

        retrieved_ids = result["ids"][0]
        id_to_record = {record["college_id"]: record for record in self.records}
        return [id_to_record[college_id] for college_id in retrieved_ids]

    def all_records(self) -> list[dict]:
        return self.records

    @property
    def embedding_model(self) -> str:
        return EMBEDDING_MODEL
