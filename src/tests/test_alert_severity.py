"""
Tests for SensorAnomalyDetector – heuristic path (no trained model).
"""

import pytest
from src.alerts.severity_classifier import (
    Severity,
    classify_gas_severity,
    classify_heartrate_severity,
    classify_incident_severity,
)


class TestGasSeverity:
    def test_normal_reading_is_low(self):
        reading = {"co_ppm": 5.0, "h2s_ppm": 1.0, "temperature_c": 30.0, "ch4_fraction": 0.01}
        assert classify_gas_severity(reading) == Severity.LOW

    def test_medium_co(self):
        reading = {"co_ppm": 40.0, "h2s_ppm": 1.0, "temperature_c": 30.0, "ch4_fraction": 0.01}
        assert classify_gas_severity(reading) in (Severity.MEDIUM, Severity.HIGH)

    def test_critical_co(self):
        reading = {"co_ppm": 210.0, "h2s_ppm": 1.0, "temperature_c": 30.0, "ch4_fraction": 0.01}
        assert classify_gas_severity(reading) == Severity.CRITICAL

    def test_critical_h2s(self):
        reading = {"co_ppm": 5.0, "h2s_ppm": 55.0, "temperature_c": 30.0, "ch4_fraction": 0.01}
        assert classify_gas_severity(reading) == Severity.CRITICAL

    def test_critical_temperature(self):
        reading = {"co_ppm": 5.0, "h2s_ppm": 1.0, "temperature_c": 115.0, "ch4_fraction": 0.01}
        assert classify_gas_severity(reading) == Severity.CRITICAL


class TestHRSeverity:
    def test_normal_hr(self):
        assert classify_heartrate_severity({"heart_rate": 75}) == Severity.LOW

    def test_borderline_high_hr(self):
        assert classify_heartrate_severity({"heart_rate": 135}) in (Severity.LOW, Severity.MEDIUM)

    def test_critical_high_hr(self):
        assert classify_heartrate_severity({"heart_rate": 210}) == Severity.CRITICAL

    def test_critical_low_hr(self):
        assert classify_heartrate_severity({"heart_rate": 30}) == Severity.CRITICAL


class TestIncidentSeverity:
    def test_fallen_worker_is_critical(self):
        inc = {"type": "FALLEN_WORKER", "severity": "HIGH"}
        assert classify_incident_severity(inc) == Severity.CRITICAL

    def test_ppe_single_violation_is_low(self):
        inc = {"type": "PPE_VIOLATION", "details": {"violations": [{"label": "no-helmet"}]}}
        assert classify_incident_severity(inc) == Severity.LOW

    def test_ppe_double_violation_is_medium(self):
        inc = {"type": "PPE_VIOLATION", "details": {"violations": [
            {"label": "no-helmet"}, {"label": "no-vest"},
        ]}}
        assert classify_incident_severity(inc) == Severity.MEDIUM

    def test_sensor_anomaly_high_score(self):
        inc = {"type": "SENSOR_ANOMALY", "anomaly_score": 0.85}
        assert classify_incident_severity(inc) == Severity.HIGH

    def test_unknown_type_defaults_to_severity_field(self):
        inc = {"type": "UNKNOWN_TYPE", "severity": "HIGH"}
        assert classify_incident_severity(inc) == Severity.HIGH
