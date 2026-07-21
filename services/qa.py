"""
Question-answering service.
Sends the user's question to Groq (running Llama 3.3) along with the
relevant documents retrieved from Pinecone, and asks it to answer
using ONLY that context -- this keeps answers grounded in real data
instead of the model just guessing from memory.
"""

from groq import Groq

import config

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = Groq(api_key=config.GROQ_API_KEY)
    return _client


def answer_question(question: str, context_docs: list[dict]) -> str:
    """
    Answers a question using only the provided context documents.
    context_docs should be the output of vectorstore.search_documents().
    """
    if not context_docs:
        return (
            "I don't have any saved information to answer this from yet. "
            "Search for a protein/gene and click 'Save to memory' first."
        )

    context_blocks = []
    for i, doc in enumerate(context_docs, start=1):
        source_label = f"[{i}] {doc['source'].upper()}"
        if doc.get("title"):
            source_label += f" — {doc['title']}"
        context_blocks.append(f"{source_label}\n{doc['text']}")

    context_text = "\n\n".join(context_blocks)

    system_prompt = (
        "You are a scientific research assistant. Answer the question using "
        "ONLY the context provided by the user. Do not use outside knowledge. "
        "If the context doesn't contain enough information to answer, say so "
        "clearly instead of guessing. When you use a fact from the context, "
        "cite it using its bracketed number, e.g. [1]."
    )

    user_prompt = f"Context:\n{context_text}\n\nQuestion: {question}\n\nAnswer:"

    client = _get_client()
    response = client.chat.completions.create(
        model=config.GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content
