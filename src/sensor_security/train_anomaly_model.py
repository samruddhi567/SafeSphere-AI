"""
SafeSphere AI – Train Anomaly Model
Trains an XGBoost binary classifier on simulated sensor data
(or real UCI Gas Sensor Array Drift data if available).

Usage:
    python -m src.sensor_security.train_anomaly_model
"""

from __future__ import annotations

import json
import pathlib
import sys

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.preprocessing import StandardScaler

from loguru import logger
from src.ingestion.sensor_simulator import SensorSimulator
from src.sensor_security.feature_engineering import extract_static_features

MODEL_DIR  = pathlib.Path("models")
MODEL_PATH = MODEL_DIR / "xgboost_anomaly.pkl"
DATA_DIR   = pathlib.Path("data/simulated")


def load_or_simulate_data() -> pd.DataFrame:
    """Load simulated gas-sensor data (generate if not present)."""
    gas_file = DATA_DIR / "gas_readings.json"
    if not gas_file.exists():
        logger.info("Generating synthetic dataset …")
        sim = SensorSimulator(anomaly_rate=0.08, seed=42)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        rows = sim.generate_gas_dataset(n_samples=8000)
        gas_file.write_text(json.dumps(rows))
    else:
        rows = json.loads(gas_file.read_text())

    df = pd.DataFrame(rows)
    logger.info("Dataset shape: {}", df.shape)
    return df


def build_features(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Extract static feature matrix X and label vector y."""
    from src.sensor_security.feature_engineering import GAS_FEATURES

    feature_cols = GAS_FEATURES
    available    = [c for c in feature_cols if c in df.columns]
    X = df[available].values.astype(float)
    y = df["label"].values.astype(int)
    return X, y, available


def train(
    n_estimators: int = 300,
    max_depth: int = 6,
    learning_rate: float = 0.05,
    subsample: float = 0.8,
    random_state: int = 42,
) -> xgb.XGBClassifier:
    df = load_or_simulate_data()
    X, y, feat_names = build_features(df)

    # Class weight to handle imbalance
    neg, pos = (y == 0).sum(), (y == 1).sum()
    scale_pos = neg / pos if pos > 0 else 1.0
    logger.info("Class balance: normal={} anomaly={} | scale_pos_weight={:.2f}", neg, pos, scale_pos)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=random_state
    )

    model = xgb.XGBClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=learning_rate,
        subsample=subsample,
        scale_pos_weight=scale_pos,
        use_label_encoder=False,
        eval_metric="logloss",
        random_state=random_state,
        tree_method="hist",
    )

    logger.info("Training XGBoost …")
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    # ── Evaluation ─────────────────────────────────────────────────────────────
    y_pred  = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    roc     = roc_auc_score(y_test, y_proba)
    logger.info("ROC-AUC: {:.4f}", roc)
    logger.info("\n{}", classification_report(y_test, y_pred, target_names=["normal","anomaly"]))

    # ── Feature importance ─────────────────────────────────────────────────────
    imp = sorted(zip(feat_names, model.feature_importances_), key=lambda x: -x[1])
    logger.info("Feature importances: {}", {k: round(float(v), 4) for k, v in imp})

    # ── Save ──────────────────────────────────────────────────────────────────
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    logger.success("Model saved to '{}'", MODEL_PATH)
    return model


if __name__ == "__main__":
    train()
