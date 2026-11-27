# SafeSphere AI – Edge Deployment Guide

## Overview

Edge deployment moves processing closer to the physical sensors, reducing:
- Latency for hazard detection (target: <100ms)
- Dependency on internet connectivity
- Bandwidth usage (process locally, send only alerts)

---

## Recommended Edge Hardware

| Tier | Device | Use Case |
|---|---|---|
| Camera Node | NVIDIA Jetson Orin NX 8GB | YOLOv8-nano PPE/fall detection |
| Sensor Node | Raspberry Pi 5 | XGBoost anomaly detection, Kafka edge agent |
| Gateway    | Industrial PC (i7 + 32GB) | Kafka broker, ChromaDB, Llama 3.2 (via Ollama) |
| Cloud Sync  | Any cloud | Alert archival, model updates |

---

## Deployment Steps

### 1. Install Ollama on Gateway

```bash
# Linux / Raspberry Pi (via Docker)
docker run -d --gpus all -v ollama:/root/.ollama -p 11434:11434 ollama/ollama
docker exec -it <container> ollama pull llama3.2
```

For CPU-only:
```bash
ollama serve &
ollama pull llama3.2
```

### 2. Run Kafka in Lightweight Mode

For edge deployments, use KRaft mode (no Zookeeper):
```bash
docker run -d \
  --name kafka-edge \
  -p 9092:9092 \
  -e KAFKA_KRAFT_MODE=true \
  -e KAFKA_PROCESS_ROLES=broker,controller \
  apache/kafka:3.7.0
```

### 3. Deploy YOLOv8-nano on Jetson

```bash
# On Jetson device
pip install ultralytics
# Export to TensorRT for 5-10x speedup on Jetson
yolo export model=models/ppe_training/weights/best.pt format=engine device=0
```

Update `.env`:
```
YOLO_MODEL=models/ppe_training/weights/best.engine
```

### 4. Frame-Skip Optimisation

Adjust `FRAME_SKIP` in `.env` to control how many frames are processed:
- `FRAME_SKIP=1`: process every frame (high CPU)
- `FRAME_SKIP=5`: process 1 in 5 frames (good for 15-30fps cameras)
- `FRAME_SKIP=10`: process 1 in 10 frames (minimal load)

### 5. Reduce ChromaDB footprint

Use the embedded ChromaDB client (no Docker needed):
```python
# In knowledge_base.py, replace HttpClient with:
client = chromadb.PersistentClient(path="./chroma_data")
```

---

## Offline Mode

When internet is unavailable:
1. Kafka operates locally (no cloud dependency)
2. Llama 3.2 via Ollama runs fully offline
3. ChromaDB is embedded (no internet required)
4. Dashboard served locally on the gateway PC
5. Alerts logged to SQLite for later sync

---

## Security Considerations

- **Encrypt Kafka topics** with TLS in production
- **Restrict API** with Bearer token authentication
- **Worker GPS and HR data** must be stored encrypted at rest
- **Network isolation**: edge devices should be on a VLAN separate from corporate IT
- **Sensor tamper detection**: physical seals + XGBoost anomaly monitoring
