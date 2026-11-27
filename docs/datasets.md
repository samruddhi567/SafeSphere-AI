# SafeSphere AI – Dataset Guide

## Dataset 1: Roboflow Construction PPE Dataset

**Purpose**: Fine-tune YOLOv8-nano for PPE compliance detection.

**Classes**: helmet, no-helmet, vest, no-vest, gloves, no-gloves, boots, no-boots, person

### Download Instructions

```bash
pip install roboflow
python - <<'EOF'
from roboflow import Roboflow
rf = Roboflow(api_key="YOUR_API_KEY")
project = rf.workspace("roboflow-universe-projects").project("construction-site-safety")
version = project.version(30)
dataset = version.download("yolov8", location="data/ppe_dataset")
EOF
```

### Train YOLOv8-nano on this dataset

```bash
yolo train \
  model=yolov8n.pt \
  data=data/ppe_dataset/data.yaml \
  epochs=100 \
  imgsz=640 \
  batch=16 \
  project=models/ppe_training \
  name=safesphere_ppe_v1
```

After training, update `YOLO_MODEL` in `.env`:
```
YOLO_MODEL=models/ppe_training/safesphere_ppe_v1/weights/best.pt
```

---

## Dataset 2: UCI Gas Sensor Array Drift Dataset

**Purpose**: Train the XGBoost sensor anomaly detector on real gas sensor drift data.

**URL**: https://archive.ics.uci.edu/dataset/270/gas+sensor+array+drift+dataset

**Description**: 13,910 measurements from 16 chemical sensors over 36 months.
Gas types: Ethanol, Ethylene, Ammonia, Acetaldehyde, Acetone, Toluene.

### Download Instructions

```bash
# Manual download
# Visit: https://archive.ics.uci.edu/dataset/270
# Download: Dataset.zip → extract to data/uci_gas_sensor/

# Or use ucimlrepo if available:
pip install ucimlrepo
python - <<'EOF'
from ucimlrepo import fetch_ucirepo
dataset = fetch_ucirepo(id=270)
X = dataset.data.features
y = dataset.data.targets
import pandas as pd
pd.concat([X, y], axis=1).to_csv("data/uci_gas_sensor/gas_sensor.csv", index=False)
EOF
```

### Using the UCI Dataset for Training

The `train_anomaly_model.py` script automatically uses simulated data.
To switch to UCI data, modify `load_or_simulate_data()` to load `data/uci_gas_sensor/gas_sensor.csv`.

---

## Synthetic Data (Default)

If neither dataset is available, `SensorSimulator` generates labelled synthetic data:

```bash
python -m src.ingestion.sensor_simulator
# → data/simulated/gas_readings.json    (8000 samples, 8% anomaly rate)
# → data/simulated/worker_readings.json (2000 samples)
```

Then train:
```bash
python -m src.sensor_security.train_anomaly_model
# → models/xgboost_anomaly.pkl
```
