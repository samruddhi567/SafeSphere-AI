"""
SafeSphere AI – Real UCI Gas Sensor Anomaly Classifier
Dataset: UCI Gas Sensor Array Drift at Different Concentrations
Format: class;concentration feat_idx:val ...  (128 features, 6 gas classes)

Gas classes:
  1=Ethanol, 2=Ethylene, 3=Ammonia, 4=Acetaldehyde, 5=Acetone, 6=Toluene
Anomaly label: Ammonia(3), Ethylene(2), Toluene(6) are industrial hazards at elevated concentration.
"""

from __future__ import annotations

import glob
import pathlib

import joblib
import xgboost as xgb
from loguru import logger
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import train_test_split

DATA_DIR  = pathlib.Path("data/gas+sensor+array+drift+dataset+at+different+concentrations (2)")
MODEL_OUT = pathlib.Path("models/xgboost_anomaly.pkl")
N_FEATURES = 128   # UCI dataset has exactly 128 sensor features


def parse_line(line: str) -> tuple[int, float, list[float]]:
    """
    Parse one line: 'class;concentration feat:val feat:val ...'
    Returns (gas_class, concentration, feature_vector)
    """
    parts = line.strip().split()
    if not parts:
        return -1, 0.0, []

    # First token: class;concentration
    label_part = parts[0]
    if ";" in label_part:
        cls_str, conc_str = label_part.split(";", 1)
    else:
        cls_str, conc_str = label_part, "0.0"

    gas_class   = int(cls_str)
    concentration = float(conc_str)

    # Remaining tokens: idx:value
    vec = [0.0] * N_FEATURES
    for token in parts[1:]:
        if ":" in token:
            idx_str, val_str = token.split(":", 1)
            idx = int(idx_str) - 1   # 1-indexed → 0-indexed
            if 0 <= idx < N_FEATURES:
                vec[idx] = float(val_str)

    return gas_class, concentration, vec


def load_dataset() -> tuple[list, list]:
    """Load all batch files and return (X, y) lists."""
    files = sorted(glob.glob(str(DATA_DIR / "batch*.dat")))
    logger.info("Found {} UCI batch files", len(files))

    X, y = [], []
    class_counts: dict[int, int] = {}

    for filepath in files:
        with open(filepath, encoding="utf-8") as fh:
            for line in fh:
                gas_class, concentration, vec = parse_line(line)
                if gas_class < 1:
                    continue
                X.append(vec)
                # Anomaly = Ammonia(3) or Ethylene(2) or Toluene(6) at high concentration
                is_hazard = int(gas_class in (2, 3, 6) and concentration >= 50.0)
                y.append(is_hazard)
                class_counts[gas_class] = class_counts.get(gas_class, 0) + 1

    logger.info("Total samples: {}  |  Features: {}", len(X), N_FEATURES)
    logger.info("Class distribution: {}", class_counts)
    normal   = sum(1 for v in y if v == 0)
    hazardous = sum(1 for v in y if v == 1)
    logger.info("Binary labels — Normal: {}  |  Hazardous Anomaly: {}", normal, hazardous)
    return X, y


def train() -> None:
    X, y = load_dataset()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    # Handle class imbalance
    neg = sum(1 for v in y_train if v == 0)
    pos = sum(1 for v in y_train if v == 1)
    scale = neg / max(pos, 1)
    logger.info("scale_pos_weight = {:.2f} (neg/pos = {}/{})", scale, neg, pos)

    model = xgb.XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.07,
        subsample=0.85,
        colsample_bytree=0.85,
        min_child_weight=3,
        scale_pos_weight=scale,
        use_label_encoder=False,
        eval_metric="logloss",
        random_state=42,
        n_jobs=-1,
    )

    logger.info("Training XGBoost on {} samples …", len(X_train))
    model.fit(X_train, y_train, verbose=False)

    preds = model.predict(X_test)
    probs = model.predict_proba(X_test)[:, 1]
    auc   = roc_auc_score(y_test, probs)

    logger.success("── Evaluation on UCI Test Set ──────────────────")
    logger.success("ROC-AUC : {:.4f}", auc)
    print(classification_report(y_test, preds, target_names=["Normal", "Hazardous"]))

    MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_OUT)
    logger.success("Model saved → {}", MODEL_OUT)


if __name__ == "__main__":
    train()
