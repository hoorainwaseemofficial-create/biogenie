"""
Vector store service.
Stores retrieved research data in Pinecone -- this is the "memory"
step of the RAG pipeline.

Uses Pinecone's own built-in embedding model (integrated inference),
so raw text is sent straight to Pinecone and it handles turning that
into embeddings internally. No separate embedding API call needed.
"""

from pinecone import Pinecone, CloudProvider, AwsRegion, EmbedModel, IndexEmbed

import config

_pinecone_client = None
_index = None

EMBED_MODEL = EmbedModel.Multilingual_E5_Large
TEXT_FIELD = "text"  # the metadata field Pinecone embeds automatically


def _get_index():
    """
    Connects to Pinecone and creates the integrated-embedding index on
    first run if it doesn't exist yet.
    """
    global _pinecone_client, _index
    if _index is not None:
        return _index

    _pinecone_client = Pinecone(api_key=config.PINECONE_API_KEY)

    if not _pinecone_client.has_index(config.PINECONE_INDEX_NAME):
        _pinecone_client.create_index_for_model(
            name=config.PINECONE_INDEX_NAME,
            cloud=CloudProvider.AWS,
            region=AwsRegion.US_EAST_1,
            embed=IndexEmbed(model=EMBED_MODEL, field_map={"text": TEXT_FIELD}),
        )

    index_info = _pinecone_client.describe_index(config.PINECONE_INDEX_NAME)
    _index = _pinecone_client.Index(host=index_info.host)
    return _index


def save_documents(documents: list[dict], namespace: str) -> int:
    """
    Stores a list of documents in Pinecone. Pinecone embeds the "text"
    field automatically -- no manual embedding step needed.
    Each document dict needs: id, text, and any extra metadata
    (e.g. title, source, url) you want to keep alongside it.
    Returns the number of documents saved.
    """
    if not documents:
        return 0

    index = _get_index()
    records = []

    for doc in documents:
        record = {"_id": doc["id"], TEXT_FIELD: doc["text"][:2000]}
        for key, value in doc.items():
            if key not in ("id", "text"):
                record[key] = value
        records.append(record)

    # Pinecone's upsert_records accepts at most 96 records per call
    for i in range(0, len(records), 96):
        index.upsert_records(namespace=namespace, records=records[i:i + 96])

    return len(records)


def get_memory_stats() -> dict:
    """
    Returns connection status and record counts from Pinecone, for
    display in the UI (e.g. a "Memory Status" panel).
    """
    try:
        index = _get_index()
        stats = index.describe_index_stats()
        return {
            "connected": True,
            "index_name": config.PINECONE_INDEX_NAME,
            "total_records": stats.get("total_vector_count", 0),
            "namespaces": list(stats.get("namespaces", {}).keys()),
        }
    except Exception:
        return {
            "connected": False,
            "index_name": config.PINECONE_INDEX_NAME,
            "total_records": 0,
            "namespaces": [],
        }


def search_documents(question: str, namespace: str, top_k: int = 5) -> list[dict]:
    """
    Searches Pinecone for the documents most relevant to a question.
    Pinecone embeds the question text automatically.
    """
    index = _get_index()

    results = index.search(
        namespace=namespace,
        query={"inputs": {"text": question}, "top_k": top_k},
    )

    matches = []
    for hit in results.get("result", {}).get("hits", []):
        fields = hit.get("fields", {})
        matches.append({
            "score": hit.get("_score", 0),
            "text": fields.get(TEXT_FIELD, ""),
            "source": fields.get("source", "unknown"),
            "title": fields.get("title", ""),
            "url": fields.get("url", ""),
        })
    return matches
