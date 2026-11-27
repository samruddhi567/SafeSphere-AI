"""
SafeSphere AI – Sensor Simulator
Generates synthetic sensor datasets for offline testing,
model training, and dashboard demo mode.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone


@dataclass
class GasReading:
    sensor_id: str
    timestamp: datetime
    co_ppm: float
    ch4_fraction: float
    h2s_ppm: float
    temperature_c: float
    humidity_pct: float
    label: int = 0   # 0 = normal, 1 = anomaly

    def to_dict(self) -> dict:
        return {
            "sensor_id":     self.sensor_id,
            "timestamp":     self.timestamp.isoformat(),
            "co_ppm":        self.co_ppm,
            "ch4_fraction":  self.ch4_fraction,
            "h2s_ppm":       self.h2s_ppm,
            "temperature_c": self.temperature_c,
            "humidity_pct":  self.humidity_pct,
            "label":         self.label,
        }


@dataclass
class WorkerReading:
    worker_id: str
    timestamp: datetime
    heart_rate: int
    spo2_pct: float
    latitude: float
    longitude: float
    zone: str
    label: int = 0

    def to_dict(self) -> dict:
        return {
            "worker_id":   self.worker_id,
            "timestamp":   self.timestamp.isoformat(),
            "heart_rate":  self.heart_rate,
            "spo2_pct":    self.spo2_pct,
            "latitude":    self.latitude,
            "longitude":   self.longitude,
            "zone":        self.zone,
            "label":       self.label,
        }


class SensorSimulator:
    """
    Generates realistic sensor time-series data including
    drift, noise, and injected anomalies.
    """

    SITE_LAT = (28.500, 28.520)
    SITE_LON = (77.200, 77.230)
    ZONES = ["Zone-A", "Zone-B", "Zone-C", "Zone-D"]

    def __init__(
        self,
        n_sensors: int = 7,
        n_workers: int = 10,
        anomaly_rate: float = 0.05,
        seed: int = 42,
    ) -> None:
        random.seed(seed)
        self.sensor_ids = [f"GAS{i:02d}" for i in range(1, n_sensors + 1)]
        self.worker_ids = [f"W{i:03d}" for i in range(1, n_workers + 1)]
        self.anomaly_rate = anomaly_rate

    # ── Gas sensor ─────────────────────────────────────────────────────────────

    def gas_reading(
        self, sensor_id: str, timestamp: datetime | None = None, force_anomaly: bool = False
    ) -> GasReading:
        ts = timestamp or datetime.now(timezone.utc)
        anomaly = force_anomaly or (random.random() < self.anomaly_rate)
        if anomaly:
            return GasReading(
                sensor_id=sensor_id, timestamp=ts,
                co_ppm=round(random.uniform(80.0, 250.0), 2),
                ch4_fraction=round(random.uniform(1.5, 5.0), 4),
                h2s_ppm=round(random.uniform(20.0, 80.0), 2),
                temperature_c=round(random.uniform(75.0, 130.0), 1),
                humidity_pct=round(random.uniform(10.0, 100.0), 1),
                label=1,
            )
        return GasReading(
            sensor_id=sensor_id, timestamp=ts,
            co_ppm=round(random.uniform(0.0, 30.0), 2),
            ch4_fraction=round(random.uniform(0.0, 0.4), 4),
            h2s_ppm=round(random.uniform(0.0, 4.0), 2),
            temperature_c=round(random.uniform(18.0, 58.0), 1),
            humidity_pct=round(random.uniform(30.0, 90.0), 1),
            label=0,
        )

    def generate_gas_dataset(
        self, n_samples: int = 5000, start: datetime | None = None
    ) -> list[dict]:
        """Generate a labelled gas-sensor dataset for XGBoost training."""
        ts = start or datetime.now(timezone.utc)
        rows = []
        for i in range(n_samples):
            sid = random.choice(self.sensor_ids)
            reading = self.gas_reading(sid, timestamp=ts + timedelta(seconds=i * 5))
            rows.append(reading.to_dict())
        return rows

    # ── Worker vitals ──────────────────────────────────────────────────────────

    def worker_reading(
        self, worker_id: str, timestamp: datetime | None = None, force_anomaly: bool = False
    ) -> WorkerReading:
        ts = timestamp or datetime.now(timezone.utc)
        anomaly = force_anomaly or (random.random() < self.anomaly_rate)
        lat = round(random.uniform(*self.SITE_LAT), 6)
        lon = round(random.uniform(*self.SITE_LON), 6)
        zone = random.choice(self.ZONES)

        if anomaly:
            hr = random.choice([random.randint(160, 220), random.randint(20, 39)])
            spo2 = round(random.uniform(80.0, 92.0), 1)
            label = 1
        else:
            hr = random.randint(60, 120)
            spo2 = round(random.uniform(94.0, 100.0), 1)
            label = 0

        return WorkerReading(
            worker_id=worker_id, timestamp=ts,
            heart_rate=hr, spo2_pct=spo2,
            latitude=lat, longitude=lon,
            zone=zone, label=label,
        )

    def generate_worker_dataset(
        self, n_samples: int = 2000, start: datetime | None = None
    ) -> list[dict]:
        ts = start or datetime.now(timezone.utc)
        rows = []
        for i in range(n_samples):
            wid = random.choice(self.worker_ids)
            reading = self.worker_reading(wid, timestamp=ts + timedelta(seconds=i * 10))
            rows.append(reading.to_dict())
        return rows


# ── CLI helper ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import json, pathlib

    sim = SensorSimulator()
    out_dir = pathlib.Path("data/simulated")
    out_dir.mkdir(parents=True, exist_ok=True)

    gas_data = sim.generate_gas_dataset(5000)
    worker_data = sim.generate_worker_dataset(2000)

    (out_dir / "gas_readings.json").write_text(json.dumps(gas_data, indent=2))
    (out_dir / "worker_readings.json").write_text(json.dumps(worker_data, indent=2))
    print(f"Generated {len(gas_data)} gas readings and {len(worker_data)} worker readings → {out_dir}")
