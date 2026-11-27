"""
SafeSphere AI – Workers Router
Worker status and location endpoints.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.db.database import WorkerDB, get_db
from src.api.models.schemas import WorkerStatus, WorkerUpdate

router = APIRouter()


@router.get("/", response_model=list[WorkerStatus])
async def list_workers(db: AsyncSession = Depends(get_db)) -> list[WorkerDB]:
    """Return the current status of all workers."""
    result = await db.execute(select(WorkerDB))
    return result.scalars().all()


@router.get("/{worker_id}", response_model=WorkerStatus)
async def get_worker(worker_id: str, db: AsyncSession = Depends(get_db)) -> WorkerDB:
    obj = await db.get(WorkerDB, worker_id)
    if obj is None:
        raise HTTPException(status_code=404, detail="Worker not found")
    return obj


@router.patch("/{worker_id}", response_model=WorkerStatus)
async def update_worker(
    worker_id: str,
    body:      WorkerUpdate,
    db:        AsyncSession = Depends(get_db),
) -> WorkerDB:
    """Update worker vitals / location from incoming sensor data."""
    obj = await db.get(WorkerDB, worker_id)
    if obj is None:
        raise HTTPException(status_code=404, detail="Worker not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(obj, field, value)
    await db.commit()
    await db.refresh(obj)
    return obj
