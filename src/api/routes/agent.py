"""
SafeSphere AI – AI Safety Copilot (RAG + ReAct Agent) Router
Exposes semantic OSHA retrieval (ChromaDB + all-MiniLM-L6-v2 embeddings)
and ReAct agent reasoning traces to the supervisor dashboard.
"""

from __future__ import annotations

import math
import os
import re
import time
from collections import Counter
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.ai_agent.knowledge_base import EMBEDDING_MODEL, SAFETY_DOCUMENTS
from src.ai_agent.retriever import (
    get_emergency_contacts,
    get_evacuation_procedure,
    get_knowledge_base,
)

router = APIRouter()


class AgentQuery(BaseModel):
    question: str = Field(..., min_length=2, max_length=600)
    zone: str | None = Field(default=None, description="Optional zone context e.g. Zone-C")
    n_results: int = Field(default=3, ge=1, le=6)


def _lexical_cosine_fallback(query: str, n_results: int = 3) -> list[dict[str, Any]]:
    """Lightweight TF cosine fallback if torch/sentence-transformers DLL is blocked."""
    tokens_q = re.findall(r"[a-z0-9]+", query.lower())
    vec_q = Counter(tokens_q)
    norm_q = math.sqrt(sum(v * v for v in vec_q.values())) or 1.0

    scored = []
    for doc in SAFETY_DOCUMENTS:
        text = f"{doc['title']} {' '.join(doc['tags'])} {doc['content']}"
        vec_d = Counter(re.findall(r"[a-z0-9]+", text.lower()))
        norm_d = math.sqrt(sum(v * v for v in vec_d.values())) or 1.0
        dot = sum(vec_q[t] * vec_d[t] for t in vec_q)
        sim = round(dot / (norm_q * norm_d), 4)
        scored.append({
            "id": doc["id"],
            "title": doc["title"],
            "category": doc["category"],
            "snippet": doc["content"].strip(),
            "similarity": sim,
            "retrieval_engine": "tf-cosine-fallback",
        })
    scored.sort(key=lambda x: x["similarity"], reverse=True)
    return scored[:n_results]


def _retrieve_with_embeddings(query: str, n_results: int = 3) -> tuple[list[dict[str, Any]], str]:
    """Query ChromaDB HNSW vector store with all-MiniLM-L6-v2 embeddings."""
    try:
        kb = get_knowledge_base()
        if kb.count() == 0:
            kb.ingest()
        hits = kb.search(query, n_results=n_results)
        formatted = []
        for h in hits:
            sim = round(max(0.0, 1.0 - float(h.get("distance", 0.5))), 4)
            formatted.append({
                "id": h["id"],
                "title": h["metadata"].get("title", h["id"]),
                "category": h["metadata"].get("category", "OSHA"),
                "snippet": h["document"],
                "similarity": sim,
                "retrieval_engine": f"chromadb-hnsw ({EMBEDDING_MODEL})",
            })
        return formatted, f"chromadb-hnsw ({EMBEDDING_MODEL})"
    except Exception:
        return _lexical_cosine_fallback(query, n_results=n_results), "tf-cosine-fallback"


def _detect_zone(question: str, explicit_zone: str | None) -> str | None:
    if explicit_zone:
        return explicit_zone
    match = re.search(r"Zone-[A-D]", question, re.IGNORECASE)
    if match:
        return f"Zone-{match.group(0)[-1].upper()}"
    return None


@router.get("/knowledge")
async def get_knowledge_metadata() -> dict[str, Any]:
    """Return RAG vector store and embedding model metadata."""
    return {
        "embedding_model": EMBEDDING_MODEL,
        "embedding_dim": 384,
        "vector_store": "ChromaDB (HNSW cosine)",
        "llm_agent": f"ReAct ({os.getenv('OLLAMA_MODEL', 'llama3.2')})",
        "document_count": len(SAFETY_DOCUMENTS),
        "documents": [
            {"id": d["id"], "title": d["title"], "category": d["category"], "tags": d["tags"]}
            for d in SAFETY_DOCUMENTS
        ],
    }


@router.post("/ask")
async def ask_copilot(body: AgentQuery) -> dict[str, Any]:
    """Run RAG retrieval + ReAct reasoning trace for a supervisor safety query."""
    t0 = time.time()
    hits, engine = _retrieve_with_embeddings(body.question, n_results=body.n_results)
    zone = _detect_zone(body.question, body.zone)

    trace: list[dict[str, str]] = [
        {
            "step": "Thought",
            "content": f"Supervisor asked: '{body.question}'. I should retrieve relevant OSHA standards from ChromaDB using {engine}.",
        },
        {
            "step": "Action",
            "content": f'search_safety_knowledge(query="{body.question}", n_results={body.n_results})',
        },
        {
            "step": "Observation",
            "content": f"Retrieved {len(hits)} OSHA documents. Top match: {hits[0]['title']} (similarity={hits[0]['similarity']})."
            if hits else "No matching documents found.",
        },
    ]

    evac_text = None
    if zone:
        evac_text = get_evacuation_procedure(zone)
        trace.append({"step": "Action", "content": f'get_evacuation_procedure(zone="{zone}")'})
        trace.append({"step": "Observation", "content": evac_text})

    contacts_text = None
    if any(k in body.question.lower() for k in ["fallen", "unconscious", "cpr", "medical", "fire", "gas", "h2s", "evacuat", "emergency"]):
        contacts_text = get_emergency_contacts()
        trace.append({"step": "Action", "content": "get_emergency_contacts()"})
        trace.append({"step": "Observation", "content": "Loaded site emergency extensions (Medical 911, Fire 101, Hazmat 555, Safety Officer 201)."})

    # Try live Ollama Llama 3.2 synthesis if available; otherwise synthesize cleanly from RAG hits
    answer = None
    llm_mode = "rag-synthesizer"
    try:
        import ollama
        context_block = "\n\n".join(f"[{h['title']}]\n{h['snippet']}" for h in hits)
        if evac_text:
            context_block += f"\n\n[Zone Evacuation]\n{evac_text}"
        resp = ollama.chat(
            model=os.getenv("OLLAMA_MODEL", "llama3.2"),
            messages=[
                {
                    "role": "system",
                    "content": "You are SafeSphere AI Safety Officer. Answer concisely in numbered action steps using ONLY the provided OSHA context.",
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context_block}\n\nQuestion: {body.question}",
                },
            ],
            options={"temperature": 0.1, "num_predict": 400},
        )
        answer = resp["message"]["content"]
        llm_mode = f"ollama ({os.getenv('OLLAMA_MODEL', 'llama3.2')})"
    except Exception:
        top = hits[0] if hits else None
        parts = []
        if top:
            parts.append(f"**Grounded Standard:** {top['title']} (Relevance: {round(top['similarity'] * 100)}%)")
            parts.append(top["snippet"])
        if evac_text:
            parts.append(f"**{zone} Evacuation Protocol:**\n{evac_text}")
        if contacts_text:
            parts.append(contacts_text)
        answer = "\n\n".join(parts)

    trace.append({"step": "Answer", "content": answer})

    return {
        "question": body.question,
        "answer": answer,
        "trace": trace,
        "sources": hits,
        "retrieval_engine": engine,
        "llm_mode": llm_mode,
        "elapsed_ms": round((time.time() - t0) * 1000, 1),
    }
