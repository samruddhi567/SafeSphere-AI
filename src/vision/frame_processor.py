"""
SafeSphere AI – Frame Processor
Orchestrates the full computer-vision pipeline:
  1. Decode incoming camera payload from Kafka
  2. Run PPE detection (YOLOv8-nano)
  3. Run fall detection
  4. Emit structured incident events
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Callable

from loguru import logger

from src.vision.fall_detector import FallDetector, FallEvent
from src.vision.ppe_detector import PPEDetector, PPEResult

FRAME_SKIP = int(os.getenv("FRAME_SKIP", "3"))   # process 1 in every N frames


class FrameProcessor:
    """
    Stateful frame processor.  Call ``process(payload)`` for each Kafka
    camera-frame message.

    Args:
        on_incident: optional callback invoked for each detected incident
                     ``(incident_dict: dict) -> None``
        use_pose:    pass to FallDetector to enable pose-based fall detection
    """

    def __init__(
        self,
        on_incident: Callable[[dict], None] | None = None,
        use_pose: bool = False,
    ) -> None:
        self.ppe_detector  = PPEDetector()
        self.fall_detector = FallDetector(use_pose=use_pose)
        self.on_incident   = on_incident
        self._frame_count: dict[str, int] = {}   # per-camera counter

    # ── Main entry ─────────────────────────────────────────────────────────────

    def process(self, payload: dict) -> list[dict]:
        """
        Process one Kafka camera-frame payload.

        Returns:
            List of incident dicts produced from this frame (may be empty).
        """
        camera_id = payload.get("camera_id", "unknown")
        timestamp = payload.get("timestamp", datetime.now(timezone.utc).isoformat())
        frame_b64 = payload.get("frame_b64", "")

        # Frame-skip logic – reduces CPU usage
        count = self._frame_count.get(camera_id, 0)
        self._frame_count[camera_id] = count + 1
        if count % FRAME_SKIP != 0:
            return []

        if not frame_b64:
            logger.debug("[FrameProcessor] Empty frame from {}", camera_id)
            return []

        incidents: list[dict] = []

        # ── PPE detection ──────────────────────────────────────────────────────
        try:
            ppe_result: PPEResult = self.ppe_detector.detect_from_b64(
                frame_b64, camera_id=camera_id, timestamp=timestamp
            )
            if ppe_result.has_violation:
                incident = self._ppe_incident(ppe_result)
                incidents.append(incident)
                if self.on_incident:
                    self.on_incident(incident)
        except Exception as exc:  # noqa: BLE001
            logger.error("[FrameProcessor] PPE detection failed: {}", exc)

        # ── Fall detection ─────────────────────────────────────────────────────
        try:
            # Re-use the same decoded frame from PPE step to avoid double-decode
            import base64

            import cv2
            import numpy as np

            jpg_bytes = base64.b64decode(frame_b64)
            buf       = np.frombuffer(jpg_bytes, dtype=np.uint8)
            frame     = cv2.imdecode(buf, cv2.IMREAD_COLOR)

            if frame is not None:
                fall_events: list[FallEvent] = self.fall_detector.detect(
                    frame, camera_id=camera_id, timestamp=timestamp
                )
                for ev in fall_events:
                    incident = self._fall_incident(ev)
                    incidents.append(incident)
                    if self.on_incident:
                        self.on_incident(incident)
        except Exception as exc:  # noqa: BLE001
            logger.error("[FrameProcessor] Fall detection failed: {}", exc)

        return incidents

    # ── Incident builders ──────────────────────────────────────────────────────

    @staticmethod
    def _ppe_incident(result: PPEResult) -> dict:
        violation_labels = [v.label for v in result.violations]
        return {
            "type":        "PPE_VIOLATION",
            "severity":    "HIGH" if len(result.violations) >= 2 else "MEDIUM",
            "camera_id":   result.camera_id,
            "timestamp":   result.timestamp,
            "description": f"PPE violation detected: {', '.join(violation_labels)}",
            "details":     result.to_dict(),
        }

    @staticmethod
    def _fall_incident(event: FallEvent) -> dict:
        return {
            "type":        "FALLEN_WORKER",
            "severity":    "CRITICAL",
            "camera_id":   event.camera_id,
            "timestamp":   event.timestamp,
            "description": "Possible fallen/incapacitated worker detected",
            "details":     event.to_dict(),
        }
