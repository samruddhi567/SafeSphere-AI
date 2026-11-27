"""
SafeSphere AI – XGBoost Sensor Anomaly Detector
Trains and serves an XGBoost binary classifier that identifies
unusual, spoofed, or unreliable sensor readings.
"""

from __future__ import annotations

import os
from pathlib import Path

import joblib
import numpy as np
import xgboost as xgb
from loguru import logger

from src.sensor_security.feature_engineering import (
    GAS_FEATURES,
    RollingFeatureExtractor,
    extract_static_features,
)

MODEL_PATH = os.getenv("MODEL_PATH", "models/xgboost_anomaly.pkl")
ANOMALY_THRESHOLD = 0.5   # probability above which a reading is flagged


class SensorAnomalyDetector:
    """
    Online anomaly detector backed by a pre-trained XGBoost model.

    Usage::

        detector = SensorAnomalyDetector()
        result = detector.predict(sensor_id="GAS01", reading={...})
        print(result["is_anomaly"])
    """

    def __init__(self, model_path: str = MODEL_PATH) -> None:
        self.model_path = model_path
        self._model: xgb.XGBClassifier | None = None
        self._extractor = RollingFeatureExtractor()
        self._load_if_exists()

    # ── Model loading ──────────────────────────────────────────────────────────

    def _load_if_exists(self) -> None:
        if Path(self.model_path).exists():
            self._model = joblib.load(self.model_path)
            logger.info("Anomaly model loaded from '{}'", self.model_path)
        else:
            logger.warning(
                "No model found at '{}'. Run train_anomaly_model.py first.", self.model_path
            )

    def load_model(self, path: str | None = None) -> None:
        """Explicitly (re-)load a model from *path* or the default path."""
        p = path or self.model_path
        self._model = joblib.load(p)
        logger.info("Model loaded from '{}'", p)

    # ── Inference ─────────────────────────────────────────────────────────────

    def predict(self, sensor_id: str, reading: dict) -> dict:
        """
        Predict whether a sensor reading is anomalous.

        Returns:
            dict with keys: is_anomaly, anomaly_score, features
        """
        features = self._extractor.update(sensor_id, reading)
        feature_names = sorted(features.keys())
        X = np.array([[features[k] for k in feature_names]])

        if self._model is None:
            # Fallback: simple threshold-based heuristic
            return self._heuristic_predict(reading, features)

        proba = self._model.predict_proba(X)[0][1]
        is_anomaly = bool(proba >= ANOMALY_THRESHOLD)

        if is_anomaly:
            logger.warning(
                "[ANOMALY] Sensor '{}' | score={:.3f} | co={} ppm",
                sensor_id, proba, reading.get("co_ppm", "?"),
            )

        return {
            "sensor_id":    sensor_id,
            "is_anomaly":   is_anomaly,
            "anomaly_score": round(float(proba), 4),
            "features":      {k: round(float(v), 4) for k, v in features.items()},
            "method":        "xgboost",
        }

    @staticmethod
    def _heuristic_predict(reading: dict, features: dict) -> dict:
        """
        Rule-based fallback used when no trained model is available.
        Flags extreme threshold breaches.
        """
        co   = reading.get("co_ppm", 0.0)
        h2s  = reading.get("h2s_ppm", 0.0)
        temp = reading.get("temperature_c", 25.0)
        hr   = reading.get("heart_rate", 70)

        is_anomaly = (co > 50.0) or (h2s > 10.0) or (temp > 75.0) or \
                     (hr > 150) or (hr < 40)

        score = 1.0 if is_anomaly else 0.0
        return {
            "sensor_id":    reading.get("sensor_id", "unknown"),
            "is_anomaly":   is_anomaly,
            "anomaly_score": score,
            "features":      features,
            "method":        "heuristic",
        }
