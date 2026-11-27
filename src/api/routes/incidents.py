"""
SafeSphere AI – Incidents Router
CRUD endpoints for safety incidents.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.db.database import IncidentDB, get_db
from src.api.models.schemas import IncidentCreate, IncidentResponse

router = APIRouter()


@router.get("/", response_model=list[IncidentResponse])
async def list_incidents(
    severity: Optional[str] = Query(None, description="Filter by severity"),
    type:     Optional[str] = Query(None, description="Filter by incident type"),
    limit:    int           = Query(50, le=200),
    db:       AsyncSession  = Depends(get_db),
) -> list[IncidentResponse]:
    """List recent incidents, optionally filtered by severity or type."""
    stmt = select(IncidentDB).order_by(desc(IncidentDB.timestamp)).limit(limit)
    if severity:
        stmt = stmt.where(IncidentDB.severity == severity.upper())
    if type:
        stmt = stmt.where(IncidentDB.type == type.upper())
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{incident_id}", response_model=IncidentResponse)
async def get_incident(incident_id: int, db: AsyncSession = Depends(get_db)) -> IncidentDB:
    obj = await db.get(IncidentDB, incident_id)
    if obj is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return obj


@router.post("/", response_model=IncidentResponse, status_code=201)
async def create_incident(
    body: IncidentCreate, db: AsyncSession = Depends(get_db)
) -> IncidentDB:
    """Manually create an incident record."""
    obj = IncidentDB(**body.model_dump())
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj


@router.patch("/{incident_id}/resolve", response_model=IncidentResponse)
async def resolve_incident(incident_id: int, db: AsyncSession = Depends(get_db)) -> IncidentDB:
    """Mark an incident as resolved."""
    obj = await db.get(IncidentDB, incident_id)
    if obj is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    obj.resolved = True
    await db.commit()
    await db.refresh(obj)
    return obj


@router.post("/simulate", response_model=IncidentResponse, status_code=201)
async def simulate_incident(
    type: str = Query("FALLEN_WORKER", description="Incident type to simulate"),
    db: AsyncSession = Depends(get_db),
) -> IncidentDB:
    """Trigger a simulated incident on demand and broadcast to dashboard for demo and screenshots."""
    from datetime import datetime, timezone
    
    presets = {
        "FALLEN_WORKER": {
            "type": "FALLEN_WORKER",
            "severity": "CRITICAL",
            "camera_id": "CAM02",
            "worker_id": "W004",
            "description": "CRITICAL: Worker Deepak Verma fallen posture detected in Zone-B. Zero mobility and elevated pulse.",
            "ai_recommendation": "OSHA 1910.151 Standard: 1. Deploy on-site medical team with cervical collar. 2. Verify worker airway and pulse. 3. Halt crane activity within 25m perimeter.",
        },
        "GAS_LEAK": {
            "type": "GAS_LEAK",
            "severity": "HIGH",
            "sensor_id": "GAS03",
            "description": "HIGH: Elevated H2S concentration (28.4 ppm, threshold: 20 ppm) detected by sensor GAS03 in Zone-C chemical storage.",
            "ai_recommendation": "OSHA 1910.120 HAZWOPER Protocol: 1. Sound local zone siren. 2. Evacuate personnel to upwind Assembly Point 2. 3. Activate exhaust scrubbers. SCBA gear required for entry.",
        },
        "PPE_VIOLATION": {
            "type": "PPE_VIOLATION",
            "severity": "HIGH",
            "camera_id": "CAM01",
            "worker_id": "W002",
            "description": "HIGH: Worker Amit Singh missing mandatory hard hat and safety vest in active crane operating zone.",
            "ai_recommendation": "OSHA 1910.135 Head Protection Directive: 1. Alert Zone-A safety supervisor. 2. Trigger wearable vibration beacon. 3. Restrict entry to heavy-equipment staging area.",
        },
        "CARDIAC_DISTRESS": {
            "type": "CARDIAC_DISTRESS",
            "severity": "HIGH",
            "worker_id": "W006",
            "description": "HIGH: Worker Vikram Rao heart rate spike (156 bpm, SpO2 93%) in Zone-C confined space.",
            "ai_recommendation": "OSHA Heat Stress & Vitals Protocol: 1. Instruct worker to immediately rest in shaded cooling area. 2. Dispatch buddy worker for assistance. 3. Provide hydration fluids.",
        },
    }

    preset = presets.get(type.upper(), presets["FALLEN_WORKER"])
    obj = IncidentDB(
        type=preset["type"],
        severity=preset["severity"],
        camera_id=preset.get("camera_id"),
        sensor_id=preset.get("sensor_id"),
        worker_id=preset.get("worker_id"),
        description=preset["description"],
        ai_recommendation=preset["ai_recommendation"],
        timestamp=datetime.now(timezone.utc),
        resolved=False,
    )
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj

