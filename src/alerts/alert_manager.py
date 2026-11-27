"""
SafeSphere AI – Alert Manager
Generates, deduplicates, and routes alerts to the dashboard
via WebSocket and (optionally) email.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import time
import uuid
from collections import defaultdict
from typing import Callable, Coroutine

from loguru import logger

from src.alerts.severity_classifier import Severity, classify_incident_severity

COOLDOWN_SECONDS = int(os.getenv("ALERT_COOLDOWN_SECONDS", "30"))


class Alert:
    """Represents a generated safety alert."""

    def __init__(self, incident: dict) -> None:
        self.alert_id  = str(uuid.uuid4())
        self.incident  = incident
        self.severity  = classify_incident_severity(incident)
        self.type      = incident.get("type", "UNKNOWN")
        self.timestamp = incident.get("timestamp", "")
        self.camera_id = incident.get("camera_id", "")
        self.sensor_id = incident.get("sensor_id", "")
        self.worker_id = incident.get("worker_id", "")
        self.description = incident.get("description", "")
        self.ai_recommendation: str | None = None

    def to_dict(self) -> dict:
        return {
            "alert_id":          self.alert_id,
            "type":              self.type,
            "severity":          self.severity.value,
            "timestamp":         self.timestamp,
            "camera_id":         self.camera_id,
            "sensor_id":         self.sensor_id,
            "worker_id":         self.worker_id,
            "description":       self.description,
            "ai_recommendation": self.ai_recommendation,
        }


class AlertManager:
    """
    Central alert manager that:
    - Deduplicates alerts (per incident type+source, cooldown window)
    - Notifies registered WebSocket callbacks
    - Triggers AI analysis for HIGH and CRITICAL incidents
    - Optionally sends email notifications
    """

    def __init__(
        self,
        on_alert: Callable[[dict], Coroutine] | None = None,
        run_ai_analysis: bool = True,
    ) -> None:
        self._on_alert         = on_alert    # async callback for WebSocket push
        self._run_ai           = run_ai_analysis
        self._cooldown_map: dict[str, float] = {}  # key → last_alert_time
        self._alert_history:   list[Alert]   = []
        self._agent            = None        # lazy-loaded ReActAgent

    # ── Main interface ─────────────────────────────────────────────────────────

    async def handle_incident(self, incident: dict) -> Alert | None:
        """
        Process an incoming incident.  Returns the generated Alert or None
        if the incident was suppressed by cooldown.
        """
        key = self._cooldown_key(incident)
        now = time.time()

        if now - self._cooldown_map.get(key, 0.0) < COOLDOWN_SECONDS:
            logger.debug("[AlertManager] Cooldown active for key '{}'", key)
            return None

        self._cooldown_map[key] = now
        alert = Alert(incident)
        self._alert_history.append(alert)

        logger.info(
            "[AlertManager] Alert {} | {} | {}",
            alert.severity.value, alert.type, alert.description[:80],
        )

        # AI analysis for HIGH / CRITICAL
        if self._run_ai and alert.severity in (Severity.HIGH, Severity.CRITICAL):
            try:
                rec = await asyncio.to_thread(self._get_ai_recommendation, incident)
                alert.ai_recommendation = rec
            except Exception as exc:
                logger.error("[AlertManager] AI analysis failed: {}", exc)

        # Push to WebSocket subscribers
        if self._on_alert:
            try:
                await self._on_alert(alert.to_dict())
            except Exception as exc:
                logger.error("[AlertManager] WebSocket push failed: {}", exc)

        return alert

    def handle_incident_sync(self, incident: dict) -> Alert | None:
        """Synchronous version of handle_incident (for non-async contexts)."""
        key = self._cooldown_key(incident)
        now = time.time()
        if now - self._cooldown_map.get(key, 0.0) < COOLDOWN_SECONDS:
            return None
        self._cooldown_map[key] = now
        alert = Alert(incident)
        self._alert_history.append(alert)
        logger.info(
            "[AlertManager] Alert {} | {} | {}",
            alert.severity.value, alert.type, alert.description[:80],
        )
        return alert

    # ── Helpers ────────────────────────────────────────────────────────────────

    @staticmethod
    def _cooldown_key(incident: dict) -> str:
        """Generate a deduplication key from incident type + source."""
        parts = [
            incident.get("type", ""),
            incident.get("camera_id", ""),
            incident.get("sensor_id", ""),
            incident.get("worker_id", ""),
        ]
        return hashlib.md5("|".join(parts).encode()).hexdigest()

    def _get_ai_recommendation(self, incident: dict) -> str:
        """Synchronously call the ReAct agent (runs in a thread pool)."""
        if self._agent is None:
            from src.ai_agent.react_agent import ReActAgent
            self._agent = ReActAgent()
        result = self._agent.analyze(incident)
        return result.get("recommendation", "")

    def get_recent_alerts(self, limit: int = 50) -> list[dict]:
        """Return the most recent alerts."""
        return [a.to_dict() for a in self._alert_history[-limit:]]

    def get_summary(self) -> dict:
        """Return alert counts grouped by severity."""
        counts: dict[str, int] = defaultdict(int)
        for a in self._alert_history:
            counts[a.severity.value] += 1
        return dict(counts)
