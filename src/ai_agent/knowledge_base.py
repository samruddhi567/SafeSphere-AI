"""
SafeSphere AI – ChromaDB Knowledge Base
Ingests safety manuals, OSHA regulations, and industrial safety
protocols into ChromaDB for semantic retrieval by the ReAct agent.
"""

from __future__ import annotations

import os
import textwrap
import uuid
from typing import Optional

import chromadb
from chromadb.config import Settings
from loguru import logger

CHROMA_HOST       = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT       = int(os.getenv("CHROMA_PORT", "8001"))
COLLECTION_NAME   = os.getenv("CHROMA_COLLECTION_SAFETY", "safety_knowledge")
EMBEDDING_MODEL   = "all-MiniLM-L6-v2"   # fast, lightweight embeddings

# ── Sample safety knowledge documents ─────────────────────────────────────────
# In production: load from PDFs (PyMuPDF), OSHA website, or company manuals.

SAFETY_DOCUMENTS = [
    {
        "id": "osha-ppe-1926.100",
        "title": "OSHA 1926.100 – Head Protection",
        "content": textwrap.dedent("""\
            OSHA Standard 1926.100 requires employees to wear protective helmets when working in
            areas where there is a possible danger of head injury from impact, falling or flying
            objects, or electrical shock and burns. Helmets must comply with ANSI Z89.1.
            Supervisors must enforce hard-hat rules in all designated areas.
            Non-compliance is a serious violation subject to OSHA citation and fines up to $15,625
            per violation.
        """),
        "category": "PPE",
        "tags": ["helmet", "head protection", "PPE", "OSHA"],
    },
    {
        "id": "osha-ppe-vest",
        "title": "ANSI/ISEA 107 – High-Visibility Safety Apparel",
        "content": textwrap.dedent("""\
            High-visibility safety vests (Class II or III) are mandatory for workers exposed to
            vehicular traffic, heavy machinery, or low-visibility conditions. ANSI/ISEA 107-2020
            specifies performance requirements for background material and retroreflective material.
            Class II vests require minimum 775 sq in background material and 201 sq in retroreflective.
            All workers in active construction or mining zones must wear appropriate visibility apparel.
        """),
        "category": "PPE",
        "tags": ["vest", "visibility", "PPE", "construction", "mining"],
    },
    {
        "id": "osha-co-exposure",
        "title": "OSHA 1910.1000 – Carbon Monoxide Exposure Limits",
        "content": textwrap.dedent("""\
            Carbon Monoxide (CO) – OSHA Permissible Exposure Limit (PEL): 50 ppm (TWA, 8h).
            NIOSH IDLH (Immediately Dangerous to Life or Health): 1200 ppm.
            Action levels:
              - 0–35 ppm: Normal operation, monitor.
              - 35–50 ppm: Increase ventilation, notify supervisor.
              - 50–200 ppm: Evacuate non-essential personnel, identify source.
              - >200 ppm: IMMEDIATE FULL EVACUATION. Sound emergency alarm.
            Workers must use SCBA when CO exceeds 50 ppm in enclosed spaces.
            Re-entry requires CO levels below 25 ppm confirmed by calibrated detector.
        """),
        "category": "Gas Safety",
        "tags": ["CO", "carbon monoxide", "gas", "IDLH", "evacuation"],
    },
    {
        "id": "osha-h2s-exposure",
        "title": "OSHA 1910.1000 – Hydrogen Sulfide Exposure Limits",
        "content": textwrap.dedent("""\
            Hydrogen Sulfide (H2S) – OSHA Ceiling Limit: 20 ppm; NIOSH IDLH: 50 ppm.
            H2S is a colourless, flammable, extremely hazardous gas with a rotten-egg odour
            that desensitises the sense of smell at high concentrations.
            Action levels:
              - 0–10 ppm: Caution. Increase monitoring frequency.
              - 10–20 ppm: Evacuate non-essential workers, activate ventilation.
              - >20 ppm: IMMEDIATE EVACUATION. Activate H2S alarm. SCBA required.
            Rescue of incapacitated workers must only be conducted by trained personnel with SCBA.
        """),
        "category": "Gas Safety",
        "tags": ["H2S", "hydrogen sulfide", "gas", "toxic", "SCBA"],
    },
    {
        "id": "fallen-worker-response",
        "title": "Fallen Worker Emergency Response Protocol",
        "content": textwrap.dedent("""\
            If a worker is found fallen or unresponsive:
            1. DO NOT move the worker unless there is immediate danger (fire, gas leak).
            2. Alert the site emergency team immediately (emergency ext. 911).
            3. Assign a trained first aider to assess the worker's condition.
            4. If unresponsive and not breathing: begin CPR immediately.
            5. Ensure the area is secured to prevent further accidents.
            6. Document the incident including time, location, and witness details.
            7. Preserve the scene for investigation after the worker receives medical care.
            8. Notify OSHA within 24 hours if the incident involves hospitalisation.
        """),
        "category": "Emergency Response",
        "tags": ["fallen worker", "unconscious", "first aid", "CPR", "emergency"],
    },
    {
        "id": "fire-evacuation",
        "title": "Industrial Site Fire Evacuation Procedure",
        "content": textwrap.dedent("""\
            On detecting fire or smoke:
            1. Activate the nearest manual fire alarm call point.
            2. Call emergency services: ext. 911 (internal) / 101 (external fire brigade).
            3. All personnel evacuate immediately via designated escape routes.
            4. Do NOT use elevators. Use fire-rated stairwells.
            5. Assemble at designated Muster Points; account for all workers.
            6. Site Safety Officer conducts headcount and reports to incident commander.
            7. Do NOT re-enter building until declared safe by fire authority.
            Muster Points: Alpha (north gate), Bravo (east assembly area), Charlie (south car park).
        """),
        "category": "Emergency Response",
        "tags": ["fire", "evacuation", "muster point", "alarm", "emergency"],
    },
    {
        "id": "sensor-integrity",
        "title": "Sensor Data Integrity and Manipulation Protocol",
        "content": textwrap.dedent("""\
            Industrial IoT sensors are potential targets for physical manipulation or cyber-attacks.
            Signs of sensor compromise: sudden flat-line readings, simultaneous anomalous spikes
            across multiple sensors, readings inconsistent with ambient conditions.

            Procedure when sensor anomaly is detected:
            1. Cross-validate with adjacent sensors in the same zone.
            2. If multiple sensors agree: treat as real hazard and respond accordingly.
            3. If isolated to single sensor: flag for manual inspection.
            4. Dispatch maintenance technician for physical inspection and recalibration.
            5. Escalate to cybersecurity team if electronic tampering is suspected.
            6. Log all sensor anomaly events with timestamps for audit trail.
        """),
        "category": "Sensor Security",
        "tags": ["sensor", "anomaly", "manipulation", "IoT security", "calibration"],
    },
    {
        "id": "general-mine-safety",
        "title": "Mining Site Safety General Guidelines",
        "content": textwrap.dedent("""\
            Key safety requirements for underground and surface mining operations:
            - All personnel must complete mandatory safety induction before site access.
            - PPE minimum: hard hat, steel-toe boots, high-vis vest, safety glasses.
            - Gas detector testing: mandatory before entering any confined space or tunnel.
            - Two-person rule: no worker may be alone in high-risk zones.
            - Emergency communication: all workers must carry functional radio or panic button.
            - Maximum permissible sound level: 85 dB (8-hour TWA) – hearing protection mandatory above.
            - Blast zones must be cleared of all personnel minimum 300 metres before detonation.
        """),
        "category": "Mining Safety",
        "tags": ["mining", "confined space", "PPE", "radio", "blast", "safety"],
    },
]


class SafetyKnowledgeBase:
    """
    ChromaDB-backed safety knowledge base with HNSW indexing.
    Supports ingestion of documents and semantic retrieval.
    """

    def __init__(self) -> None:
        self._client     = None
        self._collection = None
        self._embedder   = None

    def _get_client(self) -> chromadb.ClientAPI:
        if self._client is None:
            self._client = chromadb.PersistentClient(
                path="./chroma_data",
                settings=Settings(anonymized_telemetry=False),
            )
        return self._client

    def _get_embedder(self):
        if self._embedder is None:
            from sentence_transformers import SentenceTransformer
            try:
                self._embedder = SentenceTransformer(EMBEDDING_MODEL, local_files_only=True)
            except Exception:
                self._embedder = SentenceTransformer(EMBEDDING_MODEL)
        return self._embedder

    def _get_collection(self) -> chromadb.Collection:
        if self._collection is None:
            client = self._get_client()
            self._collection = client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    # ── Ingestion ──────────────────────────────────────────────────────────────

    def ingest(self, documents: list[dict] | None = None) -> int:
        """
        Ingest safety documents into ChromaDB.

        Args:
            documents: List of dicts with 'id', 'title', 'content', 'category', 'tags'.
                       Defaults to the built-in SAFETY_DOCUMENTS corpus.

        Returns:
            Number of documents ingested.
        """
        docs = documents or SAFETY_DOCUMENTS
        collection = self._get_collection()
        embedder   = self._get_embedder()

        ids       = [d["id"] for d in docs]
        texts     = [f"{d['title']}\n\n{d['content']}" for d in docs]
        metadatas = [
            {"title": d["title"], "category": d["category"], "tags": ",".join(d["tags"])}
            for d in docs
        ]
        embeddings = embedder.encode(texts, show_progress_bar=False).tolist()

        collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        logger.success("Ingested {} safety documents into ChromaDB.", len(docs))
        return len(docs)

    def ingest_text(self, title: str, content: str, category: str = "General") -> str:
        """Ingest a single text document. Returns the generated ID."""
        doc_id = f"custom-{uuid.uuid4().hex[:8]}"
        self.ingest([{"id": doc_id, "title": title, "content": content,
                      "category": category, "tags": []}])
        return doc_id

    # ── Retrieval ──────────────────────────────────────────────────────────────

    def search(self, query: str, n_results: int = 3) -> list[dict]:
        """
        Semantic search over the knowledge base.

        Returns:
            List of dicts: {'id', 'document', 'metadata', 'distance'}
        """
        collection = self._get_collection()
        embedder   = self._get_embedder()
        qvec       = embedder.encode([query]).tolist()

        results = collection.query(
            query_embeddings=qvec,
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )

        output = []
        for i in range(len(results["ids"][0])):
            output.append({
                "id":       results["ids"][0][i],
                "document": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": round(results["distances"][0][i], 4),
            })
        return output

    def count(self) -> int:
        """Return the number of documents in the collection."""
        return self._get_collection().count()


if __name__ == "__main__":
    kb = SafetyKnowledgeBase()
    n = kb.ingest()
    print(f"Knowledge base ready: {n} documents ingested.")
    # Quick test search
    hits = kb.search("CO gas evacuation procedure", n_results=2)
    for h in hits:
        print(f"\n[{h['metadata']['title']}] distance={h['distance']}")
        print(h["document"][:200] + "…")
