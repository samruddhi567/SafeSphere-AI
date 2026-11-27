"""
Tests for SensorAnomalyDetector – heuristic path (no trained model required).
"""

import pytest
from src.sensor_security.anomaly_detector import SensorAnomalyDetector
from src.sensor_security.feature_engineering import RollingFeatureExtractor


class TestRollingFeatureExtractor:
    def setup_method(self):
        self.extractor = RollingFeatureExtractor(window_size=5)

    def _reading(self, co=10.0, h2s=2.0, temp=30.0, ch4=0.1, hum=60.0):
        return {"co_ppm": co, "h2s_ppm": h2s, "temperature_c": temp,
                "ch4_fraction": ch4, "humidity_pct": hum}

    def test_returns_feature_dict(self):
        feats = self.extractor.update("GAS01", self._reading())
        assert isinstance(feats, dict)
        assert "co_ppm" in feats
        assert "co_ppm_mean" in feats
        assert "co_ppm_std" in feats

    def test_delta_increases_with_spike(self):
        # Feed baseline readings
        for _ in range(4):
            self.extractor.update("GAS01", self._reading(co=10.0))
        # Spike
        feats = self.extractor.update("GAS01", self._reading(co=80.0))
        assert feats["co_ppm_delta"] > 0

    def test_zscore_extreme_for_anomaly(self):
        for _ in range(8):
            self.extractor.update("S1", self._reading(co=10.0))
        feats = self.extractor.update("S1", self._reading(co=200.0))
        assert feats["co_ppm_zscore"] > 2.0


class TestSensorAnomalyDetectorHeuristic:
    """
    Test the heuristic fallback path that activates when no trained model
    is present (model file does not exist).
    """

    def setup_method(self):
        # Point to a non-existent model path to force heuristic mode
        self.detector = SensorAnomalyDetector(model_path="models/nonexistent.pkl")

    def _reading(self, co=10.0, h2s=2.0, temp=30.0, hr=75):
        return {
            "sensor_id": "GAS01",
            "co_ppm": co,
            "h2s_ppm": h2s,
            "temperature_c": temp,
            "ch4_fraction": 0.1,
            "humidity_pct": 60.0,
            "heart_rate": hr,
        }

    def test_normal_reading_not_anomaly(self):
        result = self.detector.predict("GAS01", self._reading())
        assert result["is_anomaly"] is False
        assert result["method"] in ("heuristic", "xgboost")

    def test_high_co_flagged_as_anomaly(self):
        result = self.detector.predict("GAS01", self._reading(co=120.0))
        assert result["is_anomaly"] is True

    def test_result_has_required_keys(self):
        result = self.detector.predict("GAS01", self._reading())
        for key in ("sensor_id", "is_anomaly", "anomaly_score", "features", "method"):
            assert key in result

    def test_anomaly_score_between_0_and_1(self):
        result = self.detector.predict("GAS01", self._reading(co=300.0))
        assert 0.0 <= result["anomaly_score"] <= 1.0
