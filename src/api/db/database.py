"""
SafeSphere AI – Database Layer
SQLAlchemy async ORM models and session management.
"""

from __future__ import annotations

import os
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, JSON, String, Text, func
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./safesphere.db")

engine       = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


# ── ORM Models ─────────────────────────────────────────────────────────────────

class IncidentDB(Base):
    __tablename__ = "incidents"

    id:         Mapped[int]          = mapped_column(Integer, primary_key=True, autoincrement=True)
    type:       Mapped[str]          = mapped_column(String(50))
    severity:   Mapped[str]          = mapped_column(String(20))
    camera_id:  Mapped[str | None]   = mapped_column(String(50), nullable=True)
    sensor_id:  Mapped[str | None]   = mapped_column(String(50), nullable=True)
    worker_id:  Mapped[str | None]   = mapped_column(String(50), nullable=True)
    description: Mapped[str]         = mapped_column(Text)
    details:    Mapped[dict | None]  = mapped_column(JSON, nullable=True)
    resolved:   Mapped[bool]         = mapped_column(Boolean, default=False)
    ai_recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp:  Mapped[datetime]     = mapped_column(DateTime, server_default=func.now())


class WorkerDB(Base):
    __tablename__ = "workers"

    worker_id:  Mapped[str]   = mapped_column(String(20), primary_key=True)
    name:       Mapped[str | None] = mapped_column(String(100), nullable=True)
    zone:       Mapped[str]   = mapped_column(String(20), default="Zone-A")
    latitude:   Mapped[float] = mapped_column(Float, default=28.510)
    longitude:  Mapped[float] = mapped_column(Float, default=77.215)
    heart_rate: Mapped[int]   = mapped_column(Integer, default=75)
    spo2:       Mapped[float] = mapped_column(Float, default=98.0)
    has_helmet: Mapped[bool]  = mapped_column(Boolean, default=True)
    has_vest:   Mapped[bool]  = mapped_column(Boolean, default=True)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    last_seen:  Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class SensorReadingDB(Base):
    __tablename__ = "sensor_readings"

    id:           Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    sensor_id:    Mapped[str]   = mapped_column(String(20))
    co_ppm:       Mapped[float] = mapped_column(Float, default=0.0)
    ch4_fraction: Mapped[float] = mapped_column(Float, default=0.0)
    h2s_ppm:      Mapped[float] = mapped_column(Float, default=0.0)
    temperature_c: Mapped[float] = mapped_column(Float, default=25.0)
    humidity_pct: Mapped[float] = mapped_column(Float, default=50.0)
    is_anomaly:   Mapped[bool]  = mapped_column(Boolean, default=False)
    anomaly_score: Mapped[float] = mapped_column(Float, default=0.0)
    timestamp:    Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


# ── Session dependency (used in FastAPI routes) ────────────────────────────────

async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    """Create all tables (idempotent)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def seed_initial_data() -> None:
    """Seed the database with default workers, sensors, and incidents for realistic report demonstration."""
    import random
    from datetime import timedelta
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select

        # 1. Seed Workers
        w_result = await session.execute(select(WorkerDB))
        if w_result.scalars().first() is None:
            workers_data = [
                ("W001", "Rajesh Kumar", "Zone-A", 28.5125, 77.2132, 72, 98.5, True, True, 0.12),
                ("W002", "Amit Singh",   "Zone-A", 28.5140, 77.2150, 84, 97.0, False, True, 0.78),
                ("W003", "Priya Sharma", "Zone-B", 28.5090, 77.2110, 78, 99.0, True, True, 0.08),
                ("W004", "Deepak Verma", "Zone-B", 28.5082, 77.2125, 148, 92.5, False, False, 0.95),
                ("W005", "Sunita Patel", "Zone-C", 28.5155, 77.2185, 76, 98.0, True, True, 0.15),
                ("W006", "Vikram Rao",  "Zone-C", 28.5162, 77.2201, 88, 96.5, True, False, 0.65),
                ("W007", "Neha Gupta",  "Zone-D", 28.5060, 77.2170, 70, 99.5, True, True, 0.05),
                ("W008", "Arun Joshi",   "Zone-D", 28.5048, 77.2195, 82, 98.0, True, True, 0.10),
                ("W009", "Kavita Mehta", "Zone-A", 28.5110, 77.2162, 75, 98.2, True, True, 0.14),
                ("W010", "Sanjay Nair",  "Zone-B", 28.5075, 77.2140, 90, 97.4, True, True, 0.22),
            ]
            for wid, name, zone, lat, lon, hr, spo2, helmet, vest, risk in workers_data:
                session.add(WorkerDB(
                    worker_id=wid,
                    name=name,
                    zone=zone,
                    latitude=lat,
                    longitude=lon,
                    heart_rate=hr,
                    spo2=spo2,
                    has_helmet=helmet,
                    has_vest=vest,
                    risk_score=risk,
                ))

        # 2. Seed Incidents
        inc_result = await session.execute(select(IncidentDB))
        if inc_result.scalars().first() is None:
            now = datetime.now()
            incidents_data = [
                (
                    "FALLEN_WORKER", "CRITICAL", "CAM02", None, "W004",
                    "Worker Deepak Verma fall posture detected in Zone-B. High heart rate (148 bpm) and zero mobility.",
                    "OSHA 1910.151 Standard: 1. Deploy on-site medical unit with neck immobilizer. 2. Verify worker airway and pulse. 3. Halt crane payload movement within 25m perimeter.",
                    now - timedelta(minutes=4), False
                ),
                (
                    "PPE_VIOLATION", "HIGH", "CAM01", None, "W002",
                    "Worker Amit Singh missing mandatory helmet and safety vest in active crane operating zone.",
                    "OSHA 1910.135 Head Protection Directive: 1. Notify Zone-A supervisor via radio. 2. Issue automated audio warning on worker wearable. 3. Halt machinery until equipped.",
                    now - timedelta(minutes=14), False
                ),
                (
                    "GAS_LEAK", "HIGH", None, "GAS03", None,
                    "Elevated H2S concentration (24.8 ppm, threshold: 20 ppm) detected by sensor GAS03 in Zone-C chemical storage.",
                    "OSHA 1910.120 HAZWOPER Protocol: 1. Sound local zone siren. 2. Evacuate personnel to upwind Assembly Point 2. 3. Activate exhaust scrubbers. SCBA gear required for entry.",
                    now - timedelta(minutes=28), False
                ),
                (
                    "SENSOR_ANOMALY", "MEDIUM", None, "GAS06", None,
                    "XGBoost sensor security model flagged anomalous sensor drift and baseline distortion on sensor GAS06 (Anomaly Score: 89%).",
                    "Sensor Integrity Protocol: 1. Tag sensor GAS06 for physical inspection. 2. Rely on adjacent sensors GAS05 and GAS07 for environmental tracking.",
                    now - timedelta(hours=1, minutes=10), True
                ),
            ]
            for itype, sev, cam, sens, wrk, desc, ai_rec, ts, resolved in incidents_data:
                session.add(IncidentDB(
                    type=itype,
                    severity=sev,
                    camera_id=cam,
                    sensor_id=sens,
                    worker_id=wrk,
                    description=desc,
                    ai_recommendation=ai_rec,
                    timestamp=ts,
                    resolved=resolved,
                ))

        # 3. Seed Sensor Readings
        sens_result = await session.execute(select(SensorReadingDB))
        if sens_result.scalars().first() is None:
            now = datetime.now()
            sensors = ["GAS01", "GAS02", "GAS03", "GAS04", "GAS05", "GAS06", "GAS07"]
            for i in range(40):
                ts = now - timedelta(minutes=(40 - i) * 2)
                for s in sensors:
                    is_anom = (s == "GAS03" and i >= 35) or (s == "GAS06" and i % 9 == 0)
                    co = round(random.uniform(15.0, 58.0) if is_anom else random.uniform(8.0, 24.0), 1)
                    h2s = round(random.uniform(18.0, 32.0) if is_anom else random.uniform(1.2, 7.5), 1)
                    temp = round(random.uniform(55.0, 78.0) if is_anom else random.uniform(28.0, 39.0), 1)
                    session.add(SensorReadingDB(
                        sensor_id=s,
                        co_ppm=co,
                        h2s_ppm=h2s,
                        ch4_fraction=round(random.uniform(0.01, 0.08), 3),
                        temperature_c=temp,
                        humidity_pct=round(random.uniform(50.0, 72.0), 1),
                        is_anomaly=is_anom,
                        anomaly_score=round(random.uniform(0.82, 0.96) if is_anom else random.uniform(0.02, 0.18), 2),
                        timestamp=ts,
                    ))

        await session.commit()

