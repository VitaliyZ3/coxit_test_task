import logging
import re

import faiss
import numpy as np
from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)

SUMMARY_QUERIES = [
    "What is the main topic and purpose of this document?",
    "What are the key findings, results, or conclusions?",
    "What important data, statistics, or figures are presented?",
    "What methodology or approach is described?",
    "What are the recommendations or next steps?",
]


def chunk_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split text into overlapping chunks, respecting paragraph boundaries."""
    paragraphs = re.split(r"\n{2,}", text)
    chunks: list[str] = []
    current_chunk: list[str] = []
    current_length = 0

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        para_len = len(para)

        if current_length + para_len > chunk_size and current_chunk:
            chunks.append("\n\n".join(current_chunk))
            overlap_chunk: list[str] = []
            overlap_len = 0
            for p in reversed(current_chunk):
                if overlap_len + len(p) > chunk_overlap:
                    break
                overlap_chunk.insert(0, p)
                overlap_len += len(p)
            current_chunk = overlap_chunk
            current_length = overlap_len

        current_chunk.append(para)
        current_length += para_len

    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    return chunks


async def embed_texts(texts: list[str], client: AsyncOpenAI) -> np.ndarray:
    """Embed a list of texts using OpenAI embeddings API with batching."""
    all_embeddings: list[list[float]] = []
    batch_size = 100
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = await client.embeddings.create(
            model=settings.openai_embedding_model,
            input=batch,
        )
        all_embeddings.extend([item.embedding for item in response.data])
    return np.array(all_embeddings, dtype=np.float32)


async def retrieve_relevant_chunks(
    markdown_text: str, client: AsyncOpenAI
) -> list[str]:
    """
    RAG pipeline: chunk the document, embed into FAISS, retrieve the most
    relevant chunks using summary-focused queries.
    """
    chunks = chunk_text(
        markdown_text,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    if not chunks:
        return []

    logger.info("Document split into %d chunks", len(chunks))

    if len(chunks) <= settings.top_k_chunks:
        logger.info("Document is small enough — using all chunks directly")
        return chunks

    chunk_embeddings = await embed_texts(chunks, client)

    dimension = chunk_embeddings.shape[1]
    index = faiss.IndexFlatIP(dimension)
    faiss.normalize_L2(chunk_embeddings)
    index.add(chunk_embeddings)

    query_embeddings = await embed_texts(SUMMARY_QUERIES, client)
    faiss.normalize_L2(query_embeddings)

    per_query_k = max(settings.top_k_chunks // len(SUMMARY_QUERIES), 3)
    seen_indices: set[int] = set()
    retrieved_indices: list[int] = []

    distances, indices = index.search(query_embeddings, per_query_k)
    for query_idx in range(len(SUMMARY_QUERIES)):
        for j in range(per_query_k):
            idx = int(indices[query_idx][j])
            if idx != -1 and idx not in seen_indices:
                seen_indices.add(idx)
                retrieved_indices.append(idx)

    retrieved_indices.sort()
    retrieved_indices = retrieved_indices[: settings.top_k_chunks]

    logger.info(
        "Retrieved %d unique chunks from %d total",
        len(retrieved_indices),
        len(chunks),
    )
    return [chunks[i] for i in retrieved_indices]
