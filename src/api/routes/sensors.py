"""
SafeSphere AI – Sensors Router
Sensor reading ingestion and query endpoints.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.db.database import SensorReadingDB, get_db
from src.api.models.schemas import SensorReading, SensorReadingCreate
from src.sensor_security.anomaly_detector import SensorAnomalyDetector

router  = APIRouter()
_detector = SensorAnomalyDetector()


@router.get("/", response_model=list[SensorReading])
async def list_readings(
    sensor_id:  Optional[str] = Query(None),
    anomaly_only: bool        = Query(False),
    limit:      int           = Query(100, le=500),
    db:         AsyncSession  = Depends(get_db),
) -> list[SensorReadingDB]:
    """Retrieve recent sensor readings."""
    stmt = select(SensorReadingDB).order_by(desc(SensorReadingDB.timestamp)).limit(limit)
    if sensor_id:
        stmt = stmt.where(SensorReadingDB.sensor_id == sensor_id)
    if anomaly_only:
        stmt = stmt.where(SensorReadingDB.is_anomaly == True)  # noqa: E712
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/ingest", response_model=SensorReading, status_code=201)
async def ingest_reading(
    body: SensorReadingCreate,
    db:   AsyncSession = Depends(get_db),
) -> SensorReadingDB:
    """
    Ingest a sensor reading.  Runs XGBoost anomaly detection and persists the result.
    """
    reading_dict = body.model_dump()
    result       = _detector.predict(body.sensor_id, reading_dict)

    obj = SensorReadingDB(
        **reading_dict,
        is_anomaly=result["is_anomaly"],
        anomaly_score=result["anomaly_score"],
    )
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj
