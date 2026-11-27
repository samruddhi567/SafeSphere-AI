"""
SafeSphere AI – Kafka Producer
Simulates and publishes data from cameras, gas sensors,
heart-rate monitors, and GPS devices to Kafka topics.
"""

from __future__ import annotations

import base64
import json
import os
import random
import time
import uuid
from datetime import datetime, timezone

import cv2
import numpy as np
from dotenv import load_dotenv
from kafka import KafkaProducer
from loguru import logger

load_dotenv()

# ── Kafka Configuration ────────────────────────────────────────────────────────
BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:29092")
TOPIC_CAMERA     = os.getenv("KAFKA_TOPIC_CAMERA",    "safesphere.camera.frames")
TOPIC_GAS        = os.getenv("KAFKA_TOPIC_GAS",       "safesphere.sensors.gas")
TOPIC_HEARTRATE  = os.getenv("KAFKA_TOPIC_HEARTRATE", "safesphere.sensors.heartrate")
TOPIC_GPS        = os.getenv("KAFKA_TOPIC_GPS",       "safesphere.sensors.gps")

# Simulated worker IDs and camera IDs
WORKER_IDS  = [f"W{i:03d}" for i in range(1, 11)]      # 10 workers
CAMERA_IDS  = [f"CAM{i:02d}" for i in range(1, 6)]     # 5 cameras
SENSOR_IDS  = [f"GAS{i:02d}" for i in range(1, 8)]     # 7 gas sensors

# Site boundaries (lat/lon bounding box – generic industrial site)
SITE_LAT = (28.500, 28.520)
SITE_LON = (77.200, 77.230)


def make_producer() -> KafkaProducer:
    """Create and return a configured Kafka producer."""
    return KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        key_serializer=lambda k: k.encode("utf-8") if k else None,
        retries=5,
        retry_backoff_ms=500,
    )


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── Payload generators ─────────────────────────────────────────────────────────

def generate_camera_frame(camera_id: str) -> dict:
    """
    Simulate a camera frame.
    In production this would encode a real JPEG frame from an RTSP stream.
    Here we create a synthetic 320×240 BGR image and base64-encode it.
    """
    img = np.random.randint(0, 255, (240, 320, 3), dtype=np.uint8)
    # Overlay camera ID text
    cv2.putText(img, camera_id, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    _, buffer = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 60])
    frame_b64 = base64.b64encode(buffer).decode("utf-8")
    return {
        "event_id":  str(uuid.uuid4()),
        "camera_id": camera_id,
        "timestamp": _now_iso(),
        "resolution": "320x240",
        "frame_b64":  frame_b64,
    }


def generate_gas_reading(sensor_id: str, anomaly: bool = False) -> dict:
    """Simulate a gas sensor reading (CO, CH4, H2S concentrations in ppm)."""
    if anomaly:
        co  = round(random.uniform(80.0, 200.0), 2)    # dangerous
        ch4 = round(random.uniform(1.5, 5.0), 4)       # LEL fraction
        h2s = round(random.uniform(20.0, 80.0), 2)
        temp = round(random.uniform(75.0, 120.0), 1)
    else:
        co  = round(random.uniform(0.0, 35.0), 2)
        ch4 = round(random.uniform(0.0, 0.5), 4)
        h2s = round(random.uniform(0.0, 5.0), 2)
        temp = round(random.uniform(20.0, 60.0), 1)

    return {
        "event_id":   str(uuid.uuid4()),
        "sensor_id":  sensor_id,
        "timestamp":  _now_iso(),
        "co_ppm":     co,
        "ch4_fraction": ch4,
        "h2s_ppm":    h2s,
        "temperature_c": temp,
        "humidity_pct": round(random.uniform(30.0, 95.0), 1),
        "is_simulated_anomaly": anomaly,
    }


def generate_heartrate(worker_id: str, anomaly: bool = False) -> dict:
    """Simulate a worker heart-rate reading."""
    if anomaly:
        bpm = random.choice([
            random.randint(160, 220),   # tachycardia / stress
            random.randint(20, 39),     # bradycardia / unconscious
        ])
    else:
        bpm = random.randint(60, 120)

    return {
        "event_id":   str(uuid.uuid4()),
        "worker_id":  worker_id,
        "timestamp":  _now_iso(),
        "heart_rate": bpm,
        "spo2_pct":   round(random.uniform(94.0, 100.0), 1),
        "is_simulated_anomaly": anomaly,
    }


def generate_gps(worker_id: str) -> dict:
    """Simulate a GPS location reading for a worker."""
    lat = round(random.uniform(*SITE_LAT), 6)
    lon = round(random.uniform(*SITE_LON), 6)
    return {
        "event_id":  str(uuid.uuid4()),
        "worker_id": worker_id,
        "timestamp": _now_iso(),
        "latitude":  lat,
        "longitude": lon,
        "altitude_m": round(random.uniform(0.0, 30.0), 1),
        "accuracy_m": round(random.uniform(1.0, 8.0), 2),
        "zone":      f"Zone-{random.choice(['A','B','C','D'])}",
    }


# ── Main publish loop ──────────────────────────────────────────────────────────

def run_producer(
    camera_fps: float = 0.5,   # frames per second to simulate
    sensor_hz:  float = 0.2,   # gas sensor reads/sec
    hr_hz:      float = 0.1,   # heart-rate reads/sec
    gps_hz:     float = 0.1,   # GPS reads/sec
    anomaly_probability: float = 0.05,
) -> None:
    """Continuously publish simulated data to Kafka."""
    producer = make_producer()
    logger.info("Kafka producer started. Publishing to {}", BOOTSTRAP_SERVERS)

    camera_interval  = 1.0 / camera_fps
    sensor_interval  = 1.0 / sensor_hz
    hr_interval      = 1.0 / hr_hz
    gps_interval     = 1.0 / gps_hz

    last_camera = last_sensor = last_hr = last_gps = time.time()

    try:
        while True:
            now = time.time()

            # Camera frames
            if now - last_camera >= camera_interval:
                for cam_id in CAMERA_IDS:
                    payload = generate_camera_frame(cam_id)
                    producer.send(TOPIC_CAMERA, key=cam_id, value=payload)
                last_camera = now
                logger.debug("Published {} camera frames", len(CAMERA_IDS))

            # Gas sensor readings
            if now - last_sensor >= sensor_interval:
                for sid in SENSOR_IDS:
                    is_anomaly = random.random() < anomaly_probability
                    payload = generate_gas_reading(sid, anomaly=is_anomaly)
                    producer.send(TOPIC_GAS, key=sid, value=payload)
                last_sensor = now

            # Heart-rate readings
            if now - last_hr >= hr_interval:
                for wid in WORKER_IDS:
                    is_anomaly = random.random() < anomaly_probability
                    payload = generate_heartrate(wid, anomaly=is_anomaly)
                    producer.send(TOPIC_HEARTRATE, key=wid, value=payload)
                last_hr = now

            # GPS readings
            if now - last_gps >= gps_interval:
                for wid in WORKER_IDS:
                    payload = generate_gps(wid)
                    producer.send(TOPIC_GPS, key=wid, value=payload)
                last_gps = now

            producer.flush()
            time.sleep(0.05)  # tight loop with small sleep

    except KeyboardInterrupt:
        logger.info("Producer stopped by user.")
    finally:
        producer.close()


if __name__ == "__main__":
    run_producer()
