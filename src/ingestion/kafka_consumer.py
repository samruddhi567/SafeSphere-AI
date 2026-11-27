"""
SafeSphere AI – Kafka Consumer
Reads from all sensor topics and dispatches payloads to the
appropriate processing pipelines (vision, sensor security, alerts).
"""

from __future__ import annotations

import json
import os
import threading
from typing import Callable

from dotenv import load_dotenv
from kafka import KafkaConsumer
from loguru import logger

load_dotenv()

BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:29092")
TOPIC_CAMERA     = os.getenv("KAFKA_TOPIC_CAMERA",    "safesphere.camera.frames")
TOPIC_GAS        = os.getenv("KAFKA_TOPIC_GAS",       "safesphere.sensors.gas")
TOPIC_HEARTRATE  = os.getenv("KAFKA_TOPIC_HEARTRATE", "safesphere.sensors.heartrate")
TOPIC_GPS        = os.getenv("KAFKA_TOPIC_GPS",       "safesphere.sensors.gps")
CONSUMER_GROUP   = os.getenv("KAFKA_CONSUMER_GROUP",  "safesphere-processors")


class SafeSphereConsumer:
    """
    Multi-topic Kafka consumer with per-topic handler dispatch.

    Usage::

        consumer = SafeSphereConsumer()
        consumer.register_handler(TOPIC_GAS, my_gas_handler)
        consumer.start()  # blocking
    """

    def __init__(self, topics: list[str] | None = None) -> None:
        self._topics: list[str] = topics or [
            TOPIC_CAMERA, TOPIC_GAS, TOPIC_HEARTRATE, TOPIC_GPS
        ]
        self._handlers: dict[str, list[Callable[[dict], None]]] = {}
        self._running = False

    # ── Handler registration ───────────────────────────────────────────────────

    def register_handler(self, topic: str, handler: Callable[[dict], None]) -> None:
        """Register a callable to process messages from *topic*."""
        self._handlers.setdefault(topic, []).append(handler)
        logger.info("Handler '{}' registered for topic '{}'", handler.__name__, topic)

    # ── Consumer loop ──────────────────────────────────────────────────────────

    def _make_consumer(self) -> KafkaConsumer:
        return KafkaConsumer(
            *self._topics,
            bootstrap_servers=BOOTSTRAP_SERVERS,
            group_id=CONSUMER_GROUP,
            auto_offset_reset="latest",
            enable_auto_commit=True,
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            consumer_timeout_ms=1000,   # allows checking _running flag
        )

    def start(self, block: bool = True) -> threading.Thread | None:
        """Start consuming.  If *block=False*, runs in a daemon thread."""
        self._running = True
        if block:
            self._loop()
            return None
        t = threading.Thread(target=self._loop, daemon=True, name="kafka-consumer")
        t.start()
        return t

    def stop(self) -> None:
        self._running = False

    def _loop(self) -> None:
        consumer = self._make_consumer()
        logger.info("Consumer started. Listening on: {}", self._topics)
        try:
            while self._running:
                for msg in consumer:
                    topic = msg.topic
                    payload = msg.value
                    handlers = self._handlers.get(topic, [])
                    for handler in handlers:
                        try:
                            handler(payload)
                        except Exception as exc:  # noqa: BLE001
                            logger.error(
                                "Handler '{}' failed on topic '{}': {}",
                                handler.__name__, topic, exc,
                            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Consumer loop error: {}", exc)
        finally:
            consumer.close()
            logger.info("Consumer stopped.")


# ── Default example handlers (used when running this module directly) ──────────

def _default_gas_handler(payload: dict) -> None:
    co = payload.get("co_ppm", 0)
    sid = payload.get("sensor_id", "?")
    level = "⚠ ANOMALY" if payload.get("is_simulated_anomaly") else "ok"
    logger.info("[GAS] {} | CO={} ppm | {}", sid, co, level)


def _default_hr_handler(payload: dict) -> None:
    bpm = payload.get("heart_rate", 0)
    wid = payload.get("worker_id", "?")
    level = "⚠ ANOMALY" if payload.get("is_simulated_anomaly") else "ok"
    logger.info("[HR ] {} | BPM={} | {}", wid, bpm, level)


def _default_gps_handler(payload: dict) -> None:
    wid = payload.get("worker_id", "?")
    lat = payload.get("latitude", 0)
    lon = payload.get("longitude", 0)
    logger.info("[GPS] {} | ({}, {})", wid, lat, lon)


if __name__ == "__main__":
    consumer = SafeSphereConsumer(topics=[TOPIC_GAS, TOPIC_HEARTRATE, TOPIC_GPS])
    consumer.register_handler(TOPIC_GAS, _default_gas_handler)
    consumer.register_handler(TOPIC_HEARTRATE, _default_hr_handler)
    consumer.register_handler(TOPIC_GPS, _default_gps_handler)
    consumer.start(block=True)
