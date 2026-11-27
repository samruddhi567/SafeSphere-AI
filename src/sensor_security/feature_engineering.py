"""
SafeSphere AI – Sensor Feature Engineering
Computes statistical features from raw sensor readings for XGBoost.
"""

from __future__ import annotations

from collections import deque
from typing import Deque

import numpy as np

GAS_FEATURES = ["co_ppm", "ch4_fraction", "h2s_ppm", "temperature_c", "humidity_pct"]
WINDOW_SIZE  = 10   # rolling window size


class RollingFeatureExtractor:
    """
    Maintains a sliding window of readings and extracts statistical
    features used by the XGBoost anomaly model.

    Features per sensor reading:
        - raw values
        - rolling mean & std (window = WINDOW_SIZE)
        - rate-of-change (delta from previous reading)
        - z-score relative to window
    """

    def __init__(self, window_size: int = WINDOW_SIZE) -> None:
        self.window_size = window_size
        self._windows: dict[str, Deque[dict]] = {}

    def update(self, sensor_id: str, reading: dict) -> dict:
        """
        Add a reading to the window and return the computed feature vector.

        Args:
            sensor_id: Unique identifier for the sensor.
            reading:   Raw sensor reading dict.

        Returns:
            Feature dict ready to pass to XGBoost.
        """
        if sensor_id not in self._windows:
            self._windows[sensor_id] = deque(maxlen=self.window_size)

        window = self._windows[sensor_id]
        window.append(reading)

        return self._extract(reading, window)

    def _extract(self, reading: dict, window: Deque[dict]) -> dict:
        features: dict[str, float] = {}

        for col in GAS_FEATURES:
            vals = [r.get(col, 0.0) for r in window]
            cur  = reading.get(col, 0.0)
            arr  = np.array(vals, dtype=float)

            features[col]                      = cur
            features[f"{col}_mean"]            = float(arr.mean())
            features[f"{col}_std"]             = float(arr.std()) if len(arr) > 1 else 0.0
            features[f"{col}_min"]             = float(arr.min())
            features[f"{col}_max"]             = float(arr.max())
            features[f"{col}_delta"]           = float(cur - arr[-2]) if len(arr) >= 2 else 0.0

            # z-score
            mean, std = arr.mean(), arr.std()
            features[f"{col}_zscore"] = float((cur - mean) / std) if std > 1e-9 else 0.0

        return features


def extract_static_features(reading: dict) -> dict:
    """
    Extract features from a single reading without rolling context.
    Used for training-time feature extraction on the full dataset.
    """
    features: dict[str, float] = {}
    for col in GAS_FEATURES:
        features[col] = float(reading.get(col, 0.0))
    return features
