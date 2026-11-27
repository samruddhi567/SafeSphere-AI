"""
SafeSphere AI – Dashboard Router
Aggregated summary statistics for the supervisor dashboard.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.db.database import IncidentDB, SensorReadingDB, WorkerDB, get_db
from src.api.models.schemas import DashboardSummary

router = APIRouter()


@router.get("/summary", response_model=DashboardSummary)
async def get_summary(db: AsyncSession = Depends(get_db)) -> DashboardSummary:
    """Return a real-time dashboard summary."""
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    # Worker stats
    workers_result = await db.execute(select(WorkerDB))
    workers = workers_result.scalars().all()
    total_workers        = len(workers)
    workers_in_violation = sum(1 for w in workers if not w.has_helmet or not w.has_vest)
    avg_hr = sum(w.heart_rate for w in workers) / max(total_workers, 1)
    critical_zones = list({w.zone for w in workers if not w.has_helmet or not w.has_vest})

    # Incident stats
    active_q = await db.execute(
        select(func.count()).select_from(IncidentDB).where(IncidentDB.resolved == False)  # noqa: E712
    )
    active_incidents = active_q.scalar() or 0

    today_q = await db.execute(
        select(func.count()).select_from(IncidentDB).where(IncidentDB.timestamp >= today)
    )
    incidents_today = today_q.scalar() or 0

    # Alert severity breakdown
    sev_q = await db.execute(
        select(IncidentDB.severity, func.count()).group_by(IncidentDB.severity)
    )
    alerts_by_severity = dict(sev_q.all()) or {}

    # Average gas reading
    avg_co_q = await db.execute(select(func.avg(SensorReadingDB.co_ppm)))
    avg_co   = round(float(avg_co_q.scalar() or 0.0), 2)

    return DashboardSummary(
        total_workers=total_workers,
        workers_in_violation=workers_in_violation,
        active_incidents=active_incidents,
        incidents_today=incidents_today,
        alerts_by_severity=alerts_by_severity,
        avg_co_ppm=avg_co,
        avg_heart_rate=round(avg_hr, 1),
        critical_zones=critical_zones,
        system_status="OPERATIONAL",
    )
