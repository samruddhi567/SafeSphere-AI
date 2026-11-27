"""
SafeSphere AI – Pydantic Schemas
Request / response models for all API endpoints.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


# ── Enumerations ───────────────────────────────────────────────────────────────

class SeverityEnum(str, Enum):
    LOW      = "LOW"
    MEDIUM   = "MEDIUM"
    HIGH     = "HIGH"
    CRITICAL = "CRITICAL"


class IncidentTypeEnum(str, Enum):
    PPE_VIOLATION      = "PPE_VIOLATION"
    FALLEN_WORKER      = "FALLEN_WORKER"
    GAS_ANOMALY        = "GAS_ANOMALY"
    SENSOR_ANOMALY     = "SENSOR_ANOMALY"
    HEARTRATE_ANOMALY  = "HEARTRATE_ANOMALY"


# ── Incidents ──────────────────────────────────────────────────────────────────

class IncidentCreate(BaseModel):
    type:        IncidentTypeEnum
    severity:    SeverityEnum
    camera_id:   Optional[str] = None
    sensor_id:   Optional[str] = None
    worker_id:   Optional[str] = None
    description: str
    details:     Optional[dict[str, Any]] = None

class IncidentResponse(IncidentCreate):
    id:        int
    timestamp: datetime
    resolved:  bool = False
    ai_recommendation: Optional[str] = None

    class Config:
        from_attributes = True


# ── Alerts ─────────────────────────────────────────────────────────────────────

class AlertResponse(BaseModel):
    alert_id:          str
    type:              str
    severity:          SeverityEnum
    timestamp:         str
    camera_id:         Optional[str] = None
    sensor_id:         Optional[str] = None
    worker_id:         Optional[str] = None
    description:       str
    ai_recommendation: Optional[str] = None


# ── Workers ────────────────────────────────────────────────────────────────────

class WorkerStatus(BaseModel):
    worker_id:   str
    name:        Optional[str] = None
    zone:        str
    latitude:    float
    longitude:   float
    heart_rate:  int
    spo2:        float
    has_helmet:  bool
    has_vest:    bool
    risk_score:  float = 0.0
    last_seen:   str


class WorkerUpdate(BaseModel):
    zone:        Optional[str]   = None
    latitude:    Optional[float] = None
    longitude:   Optional[float] = None
    heart_rate:  Optional[int]   = None
    spo2:        Optional[float] = None
    has_helmet:  Optional[bool]  = None
    has_vest:    Optional[bool]  = None


# ── Sensors ────────────────────────────────────────────────────────────────────

class SensorReading(BaseModel):
    sensor_id:      str
    timestamp:      str
    co_ppm:         float
    ch4_fraction:   float
    h2s_ppm:        float
    temperature_c:  float
    humidity_pct:   float
    is_anomaly:     bool = False
    anomaly_score:  float = 0.0


class SensorReadingCreate(BaseModel):
    sensor_id:     str
    co_ppm:        float = 0.0
    ch4_fraction:  float = 0.0
    h2s_ppm:       float = 0.0
    temperature_c: float = 25.0
    humidity_pct:  float = 50.0


# ── Dashboard ──────────────────────────────────────────────────────────────────

class DashboardSummary(BaseModel):
    total_workers:         int
    workers_in_violation:  int
    active_incidents:      int
    incidents_today:       int
    alerts_by_severity:    dict[str, int]
    avg_co_ppm:            float
    avg_heart_rate:        float
    critical_zones:        list[str]
    system_status:         str = "OPERATIONAL"


# ── WebSocket events ───────────────────────────────────────────────────────────

class WSEvent(BaseModel):
    event_type: str   # "incident" | "alert" | "sensor" | "worker_update"
    payload:    dict[str, Any]
    timestamp:  str
