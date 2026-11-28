"""
SafeSphere AI – FastAPI Main Application
REST API + WebSocket server for the supervisor dashboard.
"""

from __future__ import annotations

import asyncio
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Set

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

load_dotenv()

from src.api.db.database import init_db, seed_initial_data, AsyncSessionLocal, IncidentDB, SensorReadingDB, WorkerDB
from src.api.routes import agent, dashboard, incidents, sensors, workers

CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")


# ── WebSocket connection manager ───────────────────────────────────────────────

class ConnectionManager:
    """Manages active WebSocket connections for live event streaming."""

    def __init__(self) -> None:
        self.active: Set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.add(ws)
        logger.info("WS client connected. Total: {}", len(self.active))

    def disconnect(self, ws: WebSocket) -> None:
        self.active.discard(ws)
        logger.info("WS client disconnected. Total: {}", len(self.active))

    async def broadcast(self, data: dict) -> None:
        dead = set()
        for ws in list(self.active):
            try:
                await ws.send_json(data)
            except Exception:
                dead.add(ws)
        self.active -= dead


ws_manager = ConnectionManager()


# ── Application lifespan ───────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("SafeSphere AI API starting …")
    await init_db()
    await seed_initial_data()
    logger.success("Database initialised and seeded with report benchmark state.")

    # Attach WS manager to app state for route access
    app.state.ws_manager = ws_manager

    # Start background sensor simulator (demo mode)
    if os.getenv("DEMO_MODE", "true").lower() == "true":
        asyncio.create_task(_demo_event_loop(ws_manager))
        logger.info("Demo mode: synthetic event loop started.")

    yield
    logger.info("SafeSphere AI API shutting down.")


# ── App factory ────────────────────────────────────────────────────────────────

app = FastAPI(
    title="SafeSphere AI",
    description="Autonomous Industrial Safety and Threat Intelligence API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
) 

# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(incidents.router, prefix="/api/incidents", tags=["Incidents"])
app.include_router(workers.router,   prefix="/api/workers",   tags=["Workers"])
app.include_router(sensors.router,   prefix="/api/sensors",   tags=["Sensors"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(agent.router,     prefix="/api/agent",     tags=["AI Copilot"])


# ── WebSocket endpoint ─────────────────────────────────────────────────────────

@app.websocket("/ws/events")
async def websocket_endpoint(ws: WebSocket) -> None:
    await ws_manager.connect(ws)
    try:
        while True:
            # Keep alive – accept pings from client
            data = await ws.receive_text()
            if data == "ping":
                await ws.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)


# ── Health check ───────────────────────────────────────────────────────────────

@app.get("/health", tags=["System"])
async def health_check() -> dict:
    return {
        "status":    "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version":   "1.0.0",
    }


# ── Demo event loop ────────────────────────────────────────────────────────────

async def _demo_event_loop(manager: ConnectionManager) -> None:
    """
    Generates synthetic safety events matching report specifications
    and pushes them via WebSocket while persisting to database.
    """
    import random
    from src.ingestion.sensor_simulator import SensorSimulator

    sim = SensorSimulator(anomaly_rate=0.08, seed=None)

    INCIDENT_PRESETS = [
        {
            "type": "PPE_VIOLATION",
            "severity": "HIGH",
            "camera_id": "CAM01",
            "worker_id": "W002",
            "description": "Missing hard hat & high-visibility vest detected in active crane operating zone.",
            "ai_recommendation": "OSHA 1910.135 Head Protection Directive: 1. Notify Zone-A supervisor via radio. 2. Issue automated audio warning on worker wearable. 3. Halt machinery until equipped.",
        },
        {
            "type": "FALLEN_WORKER",
            "severity": "CRITICAL",
            "camera_id": "CAM02",
            "worker_id": "W004",
            "description": "Worker Deepak Verma fall posture detected in Zone-B. High heart rate (148 bpm) and zero mobility.",
            "ai_recommendation": "OSHA 1910.151 Standard: 1. Deploy on-site medical squad with cervical collar. 2. Verify worker airway and pulse. 3. Halt crane activity within 25m radius.",
        },
        {
            "type": "GAS_LEAK",
            "severity": "HIGH",
            "sensor_id": "GAS03",
            "description": "Elevated H2S concentration (28.4 ppm, threshold: 20 ppm) detected by sensor GAS03 in Zone-C chemical storage.",
            "ai_recommendation": "OSHA 1910.120 HAZWOPER Protocol: 1. Sound local zone siren. 2. Evacuate personnel to upwind Assembly Point 2. 3. Activate exhaust scrubbers. SCBA gear required for entry.",
        },
        {
            "type": "CARDIAC_DISTRESS",
            "severity": "HIGH",
            "worker_id": "W006",
            "description": "Worker Vikram Rao heart rate spike (156 bpm, SpO2 93%) in Zone-C confined space.",
            "ai_recommendation": "OSHA Heat Stress & Vitals Protocol: 1. Instruct worker to immediately rest in shaded cooling area. 2. Dispatch buddy worker for assistance. 3. Provide hydration fluids.",
        },
        {
            "type": "SENSOR_ANOMALY",
            "severity": "MEDIUM",
            "sensor_id": "GAS06",
            "description": "XGBoost sensor security model flagged drift anomaly and baseline distortion on sensor GAS06.",
            "ai_recommendation": "Sensor Integrity Protocol: 1. Mark sensor GAS06 as uncalibrated. 2. Rely on adjacent sensors GAS05 and GAS07 for tracking.",
        },
    ]

    while True:
        await asyncio.sleep(random.uniform(4.0, 7.0))
        if manager.active:
            choice = random.random()
            now_iso = datetime.now(timezone.utc).isoformat()

            if choice < 0.25:
                # Generate Incident
                preset = random.choice(INCIDENT_PRESETS)
                inc_dict = {
                    "type": preset["type"],
                    "severity": preset["severity"],
                    "camera_id": preset.get("camera_id"),
                    "sensor_id": preset.get("sensor_id"),
                    "worker_id": preset.get("worker_id"),
                    "description": preset["description"],
                    "ai_recommendation": preset["ai_recommendation"],
                    "timestamp": now_iso,
                    "resolved": False,
                }
                # Persist to database
                async with AsyncSessionLocal() as session:
                    db_obj = IncidentDB(**inc_dict)
                    session.add(db_obj)
                    await session.commit()
                    await session.refresh(db_obj)
                    inc_dict["id"] = db_obj.id

                await manager.broadcast({
                    "event_type": "incident",
                    "payload": inc_dict,
                    "timestamp": now_iso,
                })

            elif choice < 0.65:
                # Generate Sensor reading
                sens_id = f"GAS{random.randint(1,7):02d}"
                is_anom = (random.random() < 0.12)
                reading = sim.gas_reading(sens_id, force_anomaly=is_anom).to_dict()

                async with AsyncSessionLocal() as session:
                    db_sens = SensorReadingDB(
                        sensor_id=reading["sensor_id"],
                        co_ppm=reading["co_ppm"],
                        ch4_fraction=reading["ch4_fraction"],
                        h2s_ppm=reading["h2s_ppm"],
                        temperature_c=reading["temperature_c"],
                        humidity_pct=reading["humidity_pct"],
                        is_anomaly=reading["is_anomaly"],
                        anomaly_score=reading["anomaly_score"],
                    )
                    session.add(db_sens)
                    await session.commit()

                await manager.broadcast({
                    "event_type": "sensor",
                    "payload": reading,
                    "timestamp": now_iso,
                })

            else:
                # Update Worker vitals
                wid = f"W{random.randint(1,10):03d}"
                w_reading = sim.worker_reading(wid, force_anomaly=(random.random() < 0.1)).to_dict()
                await manager.broadcast({
                    "event_type": "worker_update",
                    "payload": w_reading,
                    "timestamp": now_iso,
                })
