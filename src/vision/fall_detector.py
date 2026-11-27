"""
SafeSphere AI – Fall Detector
Detects fallen / incapacitated workers using bounding-box aspect-ratio
heuristics and (optionally) pose estimation from YOLOv8-pose.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np
from loguru import logger

POSE_MODEL_PATH = os.getenv("POSE_MODEL", "yolov8n-pose.pt")
FALL_CONF_THRESHOLD = float(os.getenv("PPE_CONFIDENCE_THRESHOLD", "0.45"))

# A person is considered fallen when their bounding-box width-to-height
# ratio exceeds this value (portrait → landscape orientation flip).
FALL_ASPECT_RATIO_THRESHOLD = 1.4


@dataclass
class FallEvent:
    camera_id: str
    timestamp: str
    worker_bbox: list[float]   # [x1, y1, x2, y2] normalised
    aspect_ratio: float
    confidence: float
    method: str                # "bbox_heuristic" | "pose_estimation"

    def to_dict(self) -> dict:
        return {
            "camera_id":    self.camera_id,
            "timestamp":    self.timestamp,
            "worker_bbox":  self.worker_bbox,
            "aspect_ratio": round(self.aspect_ratio, 3),
            "confidence":   round(self.confidence, 3),
            "method":       self.method,
        }


class FallDetector:
    """
    Detect fallen workers from camera frames.

    Strategy A – Bounding-box heuristic (fast, no extra model):
        A standing person has a portrait bbox (height > width).
        If width/height > threshold → likely horizontal/fallen.

    Strategy B – Pose estimation (YOLOv8-pose):
        Uses keypoint positions to compute body orientation.
        Triggered when use_pose=True.
    """

    def __init__(self, use_pose: bool = False) -> None:
        self.use_pose = use_pose
        self._pose_model = None
        self._person_model = None
        logger.info("FallDetector initialised (use_pose={})", use_pose)

    def _load_person_model(self):
        if self._person_model is None:
            from ultralytics import YOLO
            self._person_model = YOLO("yolov8n.pt")
        return self._person_model

    def _load_pose_model(self):
        if self._pose_model is None:
            from ultralytics import YOLO
            self._pose_model = YOLO(POSE_MODEL_PATH)
        return self._pose_model

    # ── Main interface ─────────────────────────────────────────────────────────

    def detect(
        self,
        frame: np.ndarray,
        camera_id: str = "unknown",
        timestamp: str = "",
    ) -> list[FallEvent]:
        """
        Detect fallen workers in *frame*.

        Returns a list of FallEvent instances (one per detected fall).
        """
        if self.use_pose:
            return self._detect_pose(frame, camera_id, timestamp)
        return self._detect_bbox(frame, camera_id, timestamp)

    # ── Strategy A – bbox heuristic ────────────────────────────────────────────

    def _detect_bbox(
        self, frame: np.ndarray, camera_id: str, timestamp: str
    ) -> list[FallEvent]:
        model = self._load_person_model()
        h, w = frame.shape[:2]

        results = model.predict(
            source=frame, conf=FALL_CONF_THRESHOLD, classes=[0], verbose=False
        )  # class 0 = person in COCO

        events: list[FallEvent] = []
        for r in results:
            if r.boxes is None:
                continue
            for box in r.boxes:
                x1, y1, x2, y2 = box.xyxyn[0].tolist()
                bw = x2 - x1
                bh = y2 - y1
                if bh < 1e-6:
                    continue
                ratio = bw / bh
                conf  = float(box.conf[0])
                if ratio > FALL_ASPECT_RATIO_THRESHOLD:
                    event = FallEvent(
                        camera_id=camera_id,
                        timestamp=timestamp,
                        worker_bbox=[round(x1,4), round(y1,4), round(x2,4), round(y2,4)],
                        aspect_ratio=ratio,
                        confidence=conf,
                        method="bbox_heuristic",
                    )
                    events.append(event)
                    logger.warning(
                        "[FALL] Camera '{}' – possible fallen worker (ratio={:.2f})",
                        camera_id, ratio,
                    )
        return events

    # ── Strategy B – pose estimation ───────────────────────────────────────────

    def _detect_pose(
        self, frame: np.ndarray, camera_id: str, timestamp: str
    ) -> list[FallEvent]:
        """
        Use shoulder, hip, and ankle keypoints to determine whether a
        person's torso is horizontal (fallen).
        """
        model = self._load_pose_model()
        results = model.predict(source=frame, conf=FALL_CONF_THRESHOLD, verbose=False)

        events: list[FallEvent] = []
        for r in results:
            if r.keypoints is None or r.boxes is None:
                continue
            for i, kps in enumerate(r.keypoints.xyn):
                kps = kps.tolist()  # shape (17, 2)  COCO keypoints
                # Indices: 5=L-shoulder, 6=R-shoulder, 11=L-hip, 12=R-hip,
                #          15=L-ankle, 16=R-ankle
                try:
                    shoulder_y = (kps[5][1] + kps[6][1]) / 2
                    hip_y      = (kps[11][1] + kps[12][1]) / 2
                    ankle_y    = (kps[15][1] + kps[16][1]) / 2
                except (IndexError, ZeroDivisionError):
                    continue

                # If torso vertical span is very small → horizontal posture
                torso_span = abs(ankle_y - shoulder_y)
                if torso_span < 0.25:   # less than 25% of frame height
                    box = r.boxes[i]
                    x1, y1, x2, y2 = box.xyxyn[0].tolist()
                    bw = x2 - x1
                    bh = y2 - y1
                    ratio = bw / bh if bh > 1e-6 else 99.0
                    event = FallEvent(
                        camera_id=camera_id,
                        timestamp=timestamp,
                        worker_bbox=[round(x1,4), round(y1,4), round(x2,4), round(y2,4)],
                        aspect_ratio=ratio,
                        confidence=float(box.conf[0]),
                        method="pose_estimation",
                    )
                    events.append(event)
                    logger.warning(
                        "[FALL] Camera '{}' – fallen worker (pose, torso_span={:.2f})",
                        camera_id, torso_span,
                    )
        return events
