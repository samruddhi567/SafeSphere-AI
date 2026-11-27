"""
Integration tests for FastAPI endpoints.
Uses httpx AsyncClient to test the running app.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from src.api.main import app
from src.api.db.database import init_db, seed_workers


@pytest_asyncio.fixture
async def client():
    await init_db()
    await seed_workers()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


class TestHealth:
    async def test_health_returns_200(self, client):
        resp = await client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"


class TestWorkers:
    async def test_list_workers_returns_list(self, client):
        resp = await client.get("/api/workers/")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)

    async def test_get_worker_not_found(self, client):
        resp = await client.get("/api/workers/NONEXISTENT")
        assert resp.status_code == 404


class TestIncidents:
    async def test_list_incidents_empty(self, client):
        resp = await client.get("/api/incidents/")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_create_incident(self, client):
        payload = {
            "type": "PPE_VIOLATION",
            "severity": "HIGH",
            "camera_id": "CAM01",
            "description": "Test violation",
        }
        resp = await client.post("/api/incidents/", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["type"] == "PPE_VIOLATION"
        assert data["id"] is not None

    async def test_resolve_incident(self, client):
        # First create
        payload = {
            "type": "FALLEN_WORKER",
            "severity": "CRITICAL",
            "description": "Test fallen worker",
        }
        create_resp = await client.post("/api/incidents/", json=payload)
        inc_id = create_resp.json()["id"]
        # Then resolve
        resolve_resp = await client.patch(f"/api/incidents/{inc_id}/resolve")
        assert resolve_resp.status_code == 200
        assert resolve_resp.json()["resolved"] is True


class TestSensors:
    async def test_list_sensors_empty(self, client):
        resp = await client.get("/api/sensors/")
        assert resp.status_code == 200

    async def test_ingest_sensor_reading(self, client):
        payload = {
            "sensor_id": "GAS01",
            "co_ppm": 12.5,
            "ch4_fraction": 0.05,
            "h2s_ppm": 1.2,
            "temperature_c": 35.0,
            "humidity_pct": 65.0,
        }
        resp = await client.post("/api/sensors/ingest", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["sensor_id"] == "GAS01"
        assert "is_anomaly" in data


class TestDashboard:
    async def test_dashboard_summary(self, client):
        resp = await client.get("/api/dashboard/summary")
        assert resp.status_code == 200
        data = resp.json()
        for key in ("total_workers", "active_incidents", "system_status"):
            assert key in data
