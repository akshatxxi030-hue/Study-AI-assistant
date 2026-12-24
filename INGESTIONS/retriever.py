import asyncio

from langchain_core.documents import Document
from pinecone import DenseVectorQuery, SparseValues, SparseVectorQuery

from .embeddings import dense_model, generate_sparse_embeddings
from .vector_store import DENSE_FIELD, SPARSE_FIELD, TEXT_FIELD, get_pinecone_index

FIELDS = [TEXT_FIELD, "document_id", "source", "page"]


def _rrf_merge(result_lists, top_k: int = 5, k: int = 60):
    """Reciprocal Rank Fusion: records ranked high in either list come first."""
    scores, matches_by_id = {}, {}
    for matches in result_lists:
        for rank, match in enumerate(matches, start=1):
            scores[match.id] = scores.get(match.id, 0.0) + 1.0 / (k + rank)
            matches_by_id.setdefault(match.id, match)
    ranked_ids = sorted(scores, key=scores.__getitem__, reverse=True)[:top_k]
    return [(matches_by_id[mid], scores[mid]) for mid in ranked_ids]


def search(clause, user_id: str):
    return get_pinecone_index().documents.search(
        score_by=[clause], top_k=5, namespace=user_id, include_fields=FIELDS
    ).matches


async def retrieve_docs(question: str, user_id: str) -> list[Document]:
    # The clients are blocking, so each runs in a thread. Dense and sparse run at the same time.
    dense_vector, sparse_vectors = await asyncio.gather(
        asyncio.to_thread(dense_model.embed_query, question),
        asyncio.to_thread(generate_sparse_embeddings, [question], "query"),
    )

    clauses = [DenseVectorQuery(field=DENSE_FIELD, values=dense_vector)]
    if sparse_vectors[0]["indices"]:
        clauses.append(SparseVectorQuery(
            field=SPARSE_FIELD,
            sparse_values=SparseValues(**sparse_vectors[0]),
        ))

    results = await asyncio.gather(*(asyncio.to_thread(search, c, user_id) for c in clauses))

    return [
        Document(
            page_content=match[TEXT_FIELD],
            metadata={
                **{f: match[f] for f in FIELDS if f in match},
                "score": score,
                "id": match.id,
            },
        )
        for match, score in _rrf_merge(results)
    ]
