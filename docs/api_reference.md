# SafeSphere AI – API Reference

## Base URL
- **Local**: `http://localhost:8000`
- **Docker**: `http://localhost:8000`

## Authentication
Currently open (no auth). In production, add Bearer token middleware.

---

## Health

### `GET /health`
Returns system health status.

**Response**:
```json
{ "status": "healthy", "timestamp": "2026-10-04T13:00:00Z", "version": "1.0.0" }
```

---

## Incidents

### `GET /api/incidents/`
List recent incidents.

| Query Param | Type   | Description |
|---|---|---|
| `severity`  | string | Filter: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` |
| `type`      | string | Filter: `PPE_VIOLATION`, `FALLEN_WORKER`, etc. |
| `limit`     | int    | Max results (default 50, max 200) |

**Response**: Array of incident objects.

---

### `POST /api/incidents/`
Create an incident record.

**Body**:
```json
{
  "type": "PPE_VIOLATION",
  "severity": "HIGH",
  "camera_id": "CAM01",
  "description": "Worker missing helmet in Zone-B"
}
```

---

### `PATCH /api/incidents/{id}/resolve`
Mark incident as resolved.

---

## Workers

### `GET /api/workers/`
List all workers with current vitals and GPS.

### `GET /api/workers/{worker_id}`
Get a specific worker.

### `PATCH /api/workers/{worker_id}`
Update worker vitals/location.

**Body** (all fields optional):
```json
{
  "heart_rate": 82,
  "spo2": 98.5,
  "latitude": 28.511,
  "longitude": 77.216,
  "has_helmet": true,
  "has_vest": true,
  "zone": "Zone-B"
}
```

---

## Sensors

### `GET /api/sensors/`
List sensor readings.

| Query Param   | Type   | Description |
|---|---|---|
| `sensor_id`   | string | Filter by sensor |
| `anomaly_only`| bool   | Only anomalous readings |
| `limit`       | int    | Max results (default 100) |

---

### `POST /api/sensors/ingest`
Ingest a sensor reading (runs XGBoost anomaly detection).

**Body**:
```json
{
  "sensor_id": "GAS01",
  "co_ppm": 15.2,
  "ch4_fraction": 0.08,
  "h2s_ppm": 2.1,
  "temperature_c": 38.0,
  "humidity_pct": 72.0
}
```

**Response** includes `is_anomaly` and `anomaly_score` fields.

---

## Dashboard

### `GET /api/dashboard/summary`
Aggregated dashboard statistics.

**Response**:
```json
{
  "total_workers": 10,
  "workers_in_violation": 2,
  "active_incidents": 5,
  "incidents_today": 12,
  "alerts_by_severity": { "HIGH": 3, "CRITICAL": 1 },
  "avg_co_ppm": 8.5,
  "avg_heart_rate": 78.2,
  "critical_zones": ["Zone-A"],
  "system_status": "OPERATIONAL"
}
```

---

## WebSocket: Live Event Stream

### `WS /ws/events`
Connect to receive real-time safety events.

**Client → Server**: Send `"ping"` to keep connection alive.
**Server → Client**: Receives heartbeat `"pong"` and event JSON:

```json
{
  "event_type": "incident",
  "payload": {
    "type": "PPE_VIOLATION",
    "severity": "HIGH",
    "camera_id": "CAM02",
    "description": "Worker missing helmet",
    "timestamp": "2026-10-04T13:15:00Z"
  },
  "timestamp": "2026-10-04T13:15:00Z"
}
```

Event types: `incident`, `sensor`, `worker_update`

---

## Interactive Docs
When running locally: [http://localhost:8000/docs](http://localhost:8000/docs) (Swagger UI)
