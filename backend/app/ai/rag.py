"""
RAG (Retrieval-Augmented Generation) for sales/business guideline documents.

WHAT PROBLEM IS THIS SOLVING? Questions like "what's the recommended
response time for a high-priority lead?" have a real, specific answer
written down in data/documents/lead_scoring_guidelines.txt. If we just
asked the LLM directly, it would have to guess from general knowledge -
it has never seen our specific policy documents. RAG fixes this by
finding the actual relevant paragraph from our documents first, and
handing THAT to the LLM so it can answer using our real policy text
instead of guessing.

THE FOUR CONCEPTS, IN PLAIN ENGLISH:

1. DATABASE SEARCH (what we use elsewhere in this app, e.g. app/ai/tools.py)
   Looks something up by EXACT match or filter: "find suppliers WHERE
   location = 'Mumbai'". Works great for structured data (rows,
   columns) but can't search unstructured English text by MEANING.

2. EMBEDDING
   A way of turning a piece of text into a list of numbers (a
   "vector") that captures its MEANING, not its exact wording. Two
   sentences that mean similar things end up as two lists of numbers
   that are close to each other, even if they don't share any of the
   same words. This is what lets us search text semantically instead
   of by exact keyword match.

3. VECTOR SEARCH
   Once every document chunk has been turned into a vector, we can
   take a NEW piece of text (the user's question), turn it into a
   vector the same way, and find which stored vectors are closest to
   it. "Closest" here just means: their lists of numbers are
   mathematically similar. FAISS (the library we use below) is just a
   fast way to do that "find the closest vectors" search.

4. RAG (Retrieval-Augmented Generation)
   The full pattern: use vector search to RETRIEVE the most relevant
   real text chunks for a question, then hand those chunks to the LLM
   and ask it to GENERATE an answer using them. "Augmented" means the
   LLM's normal generation is backed by real retrieved text, instead
   of relying purely on what it memorized during training.

THE PIPELINE IN THIS FILE:

    data/documents/*.txt
            |
            v
    chunk_documents()      <- split each file into paragraph-sized chunks
            |
            v
    embed_texts()           <- turn each chunk into a vector (NVIDIA embedding model)
            |
            v
    FAISS index              <- stores all the vectors for fast searching
            |
            v
    search(question)        <- embed the question the same way, find closest chunks
            |
            v
    answer_question()       <- hand the retrieved chunks + question to the LLM
"""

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
    """Read every .txt file in data/documents/ into memory. Returns a
    list of {"filename": ..., "text": ...} dicts - one per file."""
    if not DOCUMENTS_DIR.exists():
        return []
    documents = []
    for path in sorted(DOCUMENTS_DIR.glob("*.txt")):
        documents.append({"filename": path.name, "text": path.read_text(encoding="utf-8")})
    return documents


def chunk_documents(documents: list[dict]) -> list[dict]:
    """
    Splits each document into smaller chunks (by blank-line-separated
    paragraphs). Chunking matters because embedding an entire document
    as one vector would blur together many different topics into one
    "average meaning" - splitting into paragraph-sized pieces means
    each chunk is about one specific thing, which makes vector search
    much more precise (e.g. the exact paragraph about response time,
    not the whole document about scoring in general).

    Returns a list of {"filename": ..., "chunk": ...} dicts.
    """
    chunks = []
    for doc in documents:
        # Split on blank lines - simple and good enough for our short,
        # well-formatted demo documents (no need for a fancier splitter).
        paragraphs = [p.strip() for p in doc["text"].split("\n\n") if p.strip()]
        for paragraph in paragraphs:
            # Skip the one-line title paragraph at the top of each file -
            # it's not useful to retrieve on its own.
            if len(paragraph.split("\n")) <= 1 and len(paragraph) < 80:
                continue
            chunks.append({"filename": doc["filename"], "chunk": paragraph})
    return chunks


def embed_texts(texts: list[str], input_type: str) -> np.ndarray:
    """
    Turns a list of strings into a 2D array of embedding vectors, one
    row per string. input_type must be "passage" for document chunks
    (used while building the index) or "query" for a user's question
    (used while searching) - this NVIDIA embedding model was trained
    to treat those two cases slightly differently, so using the wrong
    one would hurt search accuracy even though the API call itself
    would still succeed without error.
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
    index for fast similarity search. Built once (see get_index() below)
    and reused for every question, instead of re-embedding every
    document on every request.
    """

    def __init__(self, chunks: list[dict], vectors: np.ndarray):
        self.chunks = chunks
        # IndexFlatL2 = "compare every vector using plain distance,
        # keep it simple". For a handful of short documents like ours,
        # there's no need for a more complex/approximate index type -
        # a full comparison is fast enough.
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
    it for every later call (a simple in-memory cache). Rebuilding on
    every request would mean re-calling the embedding API for every
    document chunk on every question, which is slow and wasteful for
    documents that rarely change.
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
    """
    Full RAG pipeline for one question: retrieve the most relevant
    document chunks, then ask the LLM to answer using ONLY those
    chunks. Returns {"answer": str, "sources": [filenames used]}.
    """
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
