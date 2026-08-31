from pathlib import Path

import faiss
import numpy as np
from openai import OpenAI

from app.ai.llm import LLMError, chat
from app.core.config import settings

DOCUMENTS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data" / "documents"

_embedding_client = OpenAI(api_key=settings.nvidia_api_key, base_url=settings.llm_base_url)


class RAGError(Exception):
    """Raised when document retrieval or the final answer generation fails."""


def load_documents() -> list[dict]:
    if not DOCUMENTS_DIR.exists():
        return []
    documents = []
    for path in sorted(DOCUMENTS_DIR.glob("*.txt")):
        documents.append({"filename": path.name, "text": path.read_text(encoding="utf-8")})
    return documents


def chunk_documents(documents: list[dict]) -> list[dict]:
    """
    Splits each document into smaller chunks (by blank-line-separated
    paragraphs). 
    Returns a list of {"filename": ..., "chunk": ...} dicts.
    """
    chunks = []
    for doc in documents:
        paragraphs = [p.strip() for p in doc["text"].split("\n\n") if p.strip()]
        for paragraph in paragraphs:
            if len(paragraph.split("\n")) <= 1 and len(paragraph) < 80:
                continue
            chunks.append({"filename": doc["filename"], "chunk": paragraph})
    return chunks


def embed_texts(texts: list[str], input_type: str) -> np.ndarray:
    """
    Turns a list of strings into a 2D array of embedding vectors, one
    row per string. 
    """
    response = _embedding_client.embeddings.create(
        model=settings.embedding_model,
        input=texts,
        extra_body={"input_type": input_type},
    )
    vectors = [item.embedding for item in response.data]
    return np.array(vectors, dtype="float32")


class DocumentIndex:
    """
    Holds the chunked documents, their embedding vectors, and a FAISS
    index for fast similarity search. 
    """

    def __init__(self, chunks: list[dict], vectors: np.ndarray):
        self.chunks = chunks
        self.index = faiss.IndexFlatL2(vectors.shape[1])
        self.index.add(vectors)

    def search(self, query_vector: np.ndarray, top_k: int = 3) -> list[dict]:
        """Returns the top_k closest chunks to the given query vector,
        each with a distance score (lower = more similar)."""
        distances, indices = self.index.search(query_vector, top_k)
        results = []
        for distance, idx in zip(distances[0], indices[0]):
            if idx == -1:
                continue
            results.append({**self.chunks[idx], "distance": float(distance)})
        return results


_index: DocumentIndex | None = None


def get_index() -> DocumentIndex:
    """
    Builds the document index the first time it's needed, then reuses
    it for every later call (a simple in-memory cache). 
    """
    global _index
    if _index is None:
        documents = load_documents()
        chunks = chunk_documents(documents)
        if not chunks:
            raise RAGError("No documents found in data/documents/. Add some .txt files first.")
        vectors = embed_texts([c["chunk"] for c in chunks], input_type="passage")
        _index = DocumentIndex(chunks, vectors)
    return _index


def search_documents(question: str, top_k: int = 3) -> list[dict]:
    """Step: embed the question, then find the top_k most similar
    document chunks. This is the actual "vector search" step of RAG."""
    index = get_index()
    query_vector = embed_texts([question], input_type="query")
    return index.search(query_vector, top_k=top_k)


def answer_question(question: str) -> dict:
    try:
        results = search_documents(question, top_k=3)
    except Exception as exc:
        raise RAGError(f"Document search failed: {exc}") from exc

    if not results:
        return {
            "answer": "I couldn't find anything relevant in the sales guideline documents for that question.",
            "sources": [],
        }

    context = "\n\n".join(f"[From {r['filename']}]\n{r['chunk']}" for r in results)
    prompt = (
        f"Using ONLY the following excerpts from our sales guideline documents, answer the question. "
        f"If the excerpts don't actually answer it, say so honestly instead of guessing.\n\n"
        f"{context}\n\nQuestion: {question}"
    )

    try:
        answer = chat(
            [
                {
                    "role": "system",
                    "content": "You are a sales assistant that answers questions using only the provided document excerpts.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=1500,
        )
    except LLMError as exc:
        raise RAGError(str(exc)) from exc

    sources = sorted({r["filename"] for r in results})
    return {"answer": answer, "sources": sources}
