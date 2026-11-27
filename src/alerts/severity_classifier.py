"""
SafeSphere AI – Severity Classifier
Maps detected incident events to standardised severity levels.
"""

from __future__ import annotations

from enum import Enum


class Severity(str, Enum):
    LOW      = "LOW"
    MEDIUM   = "MEDIUM"
    HIGH     = "HIGH"
    CRITICAL = "CRITICAL"


# ── Thresholds ─────────────────────────────────────────────────────────────────
GAS_THRESHOLDS = {
    # (low, medium, high, critical) upper bounds for each gas type
    "co_ppm":        (10.0,  35.0,  50.0,  200.0),
    "h2s_ppm":       (2.0,   10.0,  20.0,   50.0),
    "ch4_fraction":  (0.1,   0.5,   1.0,    3.0),
    "temperature_c": (55.0,  65.0,  75.0,  110.0),
}

HR_THRESHOLDS = {
    "too_high": (130, 150, 170, 200),   # BPM upper limits per severity
    "too_low":  (55,  50,  45,   35),   # BPM lower limits per severity
}


def classify_gas_severity(reading: dict) -> Severity:
    """Classify the severity of a gas sensor reading."""
    max_level = Severity.LOW

    for field, (low_thr, med_thr, high_thr, crit_thr) in GAS_THRESHOLDS.items():
        val = reading.get(field, 0.0)
        if val >= crit_thr:
            return Severity.CRITICAL   # early exit
        elif val >= high_thr:
            max_level = Severity.HIGH
        elif val >= med_thr and max_level in (Severity.LOW,):
            max_level = Severity.MEDIUM
        elif val >= low_thr and max_level == Severity.LOW:
            max_level = Severity.LOW

    return max_level


def classify_heartrate_severity(reading: dict) -> Severity:
    """Classify the severity of a heart-rate reading."""
    hr = reading.get("heart_rate", 70)

    # Too high
    for threshold, level in zip(
        HR_THRESHOLDS["too_high"],
        [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL],
    ):
        if hr > threshold:
            return level

    # Too low
    for threshold, level in zip(
        HR_THRESHOLDS["too_low"],
        [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL],
    ):
        if hr < threshold:
            return level

    return Severity.LOW


def classify_incident_severity(incident: dict) -> Severity:
    """
    Classify the severity of a generic incident dict.

    Supports:
        type = "PPE_VIOLATION" | "FALLEN_WORKER" | "GAS_ANOMALY"
               | "SENSOR_ANOMALY" | "HEARTRATE_ANOMALY"
    """
    itype = incident.get("type", "")

    if itype == "FALLEN_WORKER":
        return Severity.CRITICAL

    if itype == "GAS_ANOMALY":
        return classify_gas_severity(incident.get("details", incident))

    if itype == "HEARTRATE_ANOMALY":
        return classify_heartrate_severity(incident.get("details", incident))

    if itype == "PPE_VIOLATION":
        n_violations = len(incident.get("details", {}).get("violations", []))
        if n_violations >= 3:
            return Severity.HIGH
        if n_violations >= 2:
            return Severity.MEDIUM
        return Severity.LOW

    if itype == "SENSOR_ANOMALY":
        score = incident.get("anomaly_score", 0.5)
        if score >= 0.9:
            return Severity.CRITICAL
        if score >= 0.7:
            return Severity.HIGH
        if score >= 0.5:
            return Severity.MEDIUM
        return Severity.LOW

    # Default: use pre-assigned severity or LOW
    raw = incident.get("severity", "LOW")
    try:
        return Severity(raw.upper())
    except ValueError:
        return Severity.LOW
