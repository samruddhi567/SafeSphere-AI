"""
SafeSphere AI – HNSW Retriever
Thin wrapper around SafetyKnowledgeBase for use inside the ReAct agent.
"""

from __future__ import annotations

from src.ai_agent.knowledge_base import SafetyKnowledgeBase

_kb_singleton: SafetyKnowledgeBase | None = None


def get_knowledge_base() -> SafetyKnowledgeBase:
    """Return (and lazily initialise) the shared SafetyKnowledgeBase instance."""
    global _kb_singleton
    if _kb_singleton is None:
        _kb_singleton = SafetyKnowledgeBase()
    return _kb_singleton


def search_safety_knowledge(query: str, n_results: int = 3) -> str:
    """
    Tool function used by the ReAct agent.
    Returns a formatted string of the top-k relevant safety documents.
    """
    kb   = get_knowledge_base()
    hits = kb.search(query, n_results=n_results)

    if not hits:
        return "No relevant safety protocols found for this query."

    parts = []
    for i, h in enumerate(hits, 1):
        title    = h["metadata"].get("title", "Unknown")
        category = h["metadata"].get("category", "")
        snippet  = h["document"][:600].replace("\n", " ")
        parts.append(f"[{i}] **{title}** ({category})\n{snippet}")

    return "\n\n".join(parts)


def get_evacuation_procedure(zone: str) -> str:
    """Return the evacuation procedure for a specific zone."""
    procedures = {
        "Zone-A": (
            "Zone-A evacuation: Sound RED alarm. All personnel exit via Tunnel Exit-A1 (north). "
            "Assemble at Muster Point Alpha. Emergency SCBA available at cache EC-03."
        ),
        "Zone-B": (
            "Zone-B evacuation: Sound RED alarm. Exit via stairwell B2 or emergency door B-East. "
            "Assemble at Muster Point Bravo. First aid kit at station B-FA-01."
        ),
        "Zone-C": (
            "Zone-C evacuation: Sound RED alarm. Exit via main corridor south. "
            "Assemble at Muster Point Charlie (south car park)."
        ),
        "Zone-D": (
            "Zone-D evacuation: Sound RED alarm. Exit via emergency gate D-West. "
            "Assemble at Muster Point Delta. Fire extinguishers at D-FE-01 through D-FE-04."
        ),
    }
    return procedures.get(zone, f"General evacuation: sound alarm and exit to nearest muster point.")


def get_emergency_contacts() -> str:
    """Return the site emergency contact directory."""
    return (
        "EMERGENCY CONTACTS:\n"
        "  Medical Emergency:    ext. 911 (internal) / 102 (ambulance)\n"
        "  Fire Brigade:         ext. 101 (internal) / 101 (external)\n"
        "  Hazmat Response Team: ext. 555\n"
        "  Site Safety Officer:  ext. 201\n"
        "  Security Control:     ext. 100\n"
        "  Hospital (nearest):   +91-11-2345-6789\n"
    )
