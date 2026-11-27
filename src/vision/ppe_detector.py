"""
SafeSphere AI – PPE Detector
Uses YOLOv8-nano to detect personal protective equipment (PPE)
violations in camera frames: missing helmets, vests, gloves, boots.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

import numpy as np
from loguru import logger

# ── Constants ─────────────────────────────────────────────────────────────────
YOLO_MODEL_PATH  = os.getenv("YOLO_MODEL", "yolov8n.pt")
CONF_THRESHOLD   = float(os.getenv("PPE_CONFIDENCE_THRESHOLD", "0.45"))

# Default COCO class labels for the pre-trained model.
# In production replace with the Roboflow PPE fine-tuned model whose labels
# include: helmet, no-helmet, vest, no-vest, gloves, boots, person, etc.
PPE_CLASSES = {
    "helmet":    0,
    "no-helmet": 1,
    "vest":      2,
    "no-vest":   3,
    "gloves":    4,
    "no-gloves": 5,
    "boots":     6,
    "no-boots":  7,
    "person":    8,
}

VIOLATION_CLASSES = {"no-helmet", "no-vest", "no-gloves", "no-boots"}


@dataclass
class Detection:
    label: str
    confidence: float
    bbox: list[float]      # [x1, y1, x2, y2] normalised 0-1
    is_violation: bool = field(init=False)

    def __post_init__(self) -> None:
        self.is_violation = self.label in VIOLATION_CLASSES


@dataclass
class PPEResult:
    camera_id: str
    timestamp: str
    violations: list[Detection]
    detections: list[Detection]
    frame_shape: tuple[int, int]   # (height, width)

    @property
    def has_violation(self) -> bool:
        return len(self.violations) > 0

    def to_dict(self) -> dict:
        return {
            "camera_id":    self.camera_id,
            "timestamp":    self.timestamp,
            "has_violation": self.has_violation,
            "violation_count": len(self.violations),
            "violations": [
                {
                    "label":      d.label,
                    "confidence": round(d.confidence, 3),
                    "bbox":       d.bbox,
                }
                for d in self.violations
            ],
            "all_detections": [
                {
                    "label":      d.label,
                    "confidence": round(d.confidence, 3),
                    "bbox":       d.bbox,
                }
                for d in self.detections
            ],
        }


class PPEDetector:
    """
    YOLOv8-nano based PPE compliance detector.

    Downloads the model on first use.  In production, point YOLO_MODEL
    to a fine-tuned checkpoint trained on the Roboflow PPE dataset.
    """

    def __init__(
        self,
        model_path: str = YOLO_MODEL_PATH,
        conf_threshold: float = CONF_THRESHOLD,
    ) -> None:
        self.conf_threshold = conf_threshold
        self._model = None
        self._model_path = model_path
        logger.info("PPEDetector initialised (model={})", model_path)

    def _load_model(self):
        """Lazy-load the YOLO model to avoid import-time overhead."""
        if self._model is None:
            from ultralytics import YOLO  # noqa: PLC0415
            self._model = YOLO(self._model_path)
            logger.info("YOLOv8-nano model loaded from '{}'", self._model_path)
        return self._model

    # ── Inference ─────────────────────────────────────────────────────────────

    def detect(
        self,
        frame: np.ndarray,
        camera_id: str = "unknown",
        timestamp: str = "",
    ) -> PPEResult:
        """
        Run PPE detection on a single frame.

        Args:
            frame:      BGR numpy array (H, W, 3).
            camera_id:  Identifier of the camera.
            timestamp:  ISO8601 timestamp string.

        Returns:
            PPEResult with all detections and violation list.
        """
        model = self._load_model()
        h, w = frame.shape[:2]

        results = model.predict(
            source=frame,
            conf=self.conf_threshold,
            verbose=False,
        )

        detections: list[Detection] = []
        for r in results:
            if r.boxes is None:
                continue
            for box in r.boxes:
                cls_id = int(box.cls[0])
                label  = model.names.get(cls_id, str(cls_id))
                conf   = float(box.conf[0])
                x1, y1, x2, y2 = box.xyxyn[0].tolist()  # normalised
                detections.append(Detection(
                    label=label,
                    confidence=conf,
                    bbox=[round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4)],
                ))

        violations = [d for d in detections if d.is_violation]

        if violations:
            labels = [v.label for v in violations]
            logger.warning(
                "[PPE] Camera '{}' – violations detected: {}", camera_id, labels
            )

        return PPEResult(
            camera_id=camera_id,
            timestamp=timestamp,
            violations=violations,
            detections=detections,
            frame_shape=(h, w),
        )

    def detect_from_b64(
        self, frame_b64: str, camera_id: str = "unknown", timestamp: str = ""
    ) -> PPEResult:
        """Decode a base64-encoded JPEG frame and run detection."""
        import base64
        import cv2

        jpg_bytes = base64.b64decode(frame_b64)
        buf = np.frombuffer(jpg_bytes, dtype=np.uint8)
        frame = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError("Failed to decode frame from base64 payload.")
        return self.detect(frame, camera_id=camera_id, timestamp=timestamp)
