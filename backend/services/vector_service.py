"""
Vector store abstraction — wraps ChromaDB.
Handles add / search / delete of document chunks.
"""
import os
from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_huggingface.embeddings import HuggingFaceEmbeddings
from backend.config import settings
from loguru import logger


class VectorService:
    _instance = None
    _vectorstore: Chroma = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_store()
        return cls._instance

    def _init_store(self):
        os.makedirs(settings.VECTOR_STORE_PATH, exist_ok=True)
        logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=settings.EMBEDDING_MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        self._vectorstore = Chroma(
            collection_name="rbac_rag_docs",
            embedding_function=self.embeddings,
            persist_directory=settings.VECTOR_STORE_PATH,
        )
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        logger.info("Vector store ready ✅")

    async def add_document(
        self,
        doc_id: str,
        text: str,
        metadata: Dict[str, Any],
    ) -> int:
        chunks = self.splitter.split_text(text)
        if not chunks:
            return 0

        metadatas = [{**metadata, "chunk_index": i} for i in range(len(chunks))]
        ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]

        self._vectorstore.add_texts(texts=chunks, metadatas=metadatas, ids=ids)
        logger.info(f"Added {len(chunks)} chunks for doc {doc_id}")
        return len(chunks)

    async def similarity_search(
        self,
        query: str,
        accessible_doc_ids: List[str],
        top_k: int = 4,
    ) -> List[Dict[str, Any]]:
        if not accessible_doc_ids:
            return []

        # ChromaDB where filter — only return chunks from accessible docs
        where_filter = {"doc_id": {"$in": accessible_doc_ids}}

        results = self._vectorstore.similarity_search_with_relevance_scores(
            query=query,
            k=top_k,
            filter=where_filter,
        )
        return [
            {
                "content":  doc.page_content,
                "metadata": doc.metadata,
                "score":    score,
            }
            for doc, score in results
        ]

    async def delete_document(self, doc_id: str):
        # Delete all chunks belonging to this document
        self._vectorstore.delete(where={"doc_id": doc_id})
        logger.info(f"Deleted chunks for doc {doc_id}")