# SafeSphere AI – System Architecture

## Overview

SafeSphere AI is a multi-layer autonomous safety monitoring platform.

```
┌─────────────────────────────────────────────────────────────────────┐
│                         DATA SOURCES                                │
│  Cameras (RTSP) │ Gas Sensors (MQTT) │ Heart Rate │ GPS Trackers   │
└────────┬─────────────────┬────────────────┬──────────┬─────────────┘
         │                 │                │          │
         ▼                 ▼                ▼          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    APACHE KAFKA  (Message Streaming)                │
│  Topics: camera.frames │ sensors.gas │ sensors.heartrate │ gps     │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
         ┌──────────────────────┼──────────────────────┐
         ▼                      ▼                      ▼
┌─────────────────┐   ┌─────────────────┐   ┌──────────────────────┐
│ Computer Vision │   │ Sensor Security │   │ Worker Graph (GNN)   │
│  YOLOv8-nano    │   │  XGBoost        │   │  GCN / GraphSAGE     │
│  - PPE detect   │   │  Anomaly detect │   │  Proximity risk score│
│  - Fall detect  │   │  Drift detect   │   │  Worker relationships│
└────────┬────────┘   └────────┬────────┘   └──────────┬───────────┘
         │                     │                        │
         └─────────────────────┼────────────────────────┘
                               ▼
             ┌─────────────────────────────────┐
             │       AI ANALYSIS LAYER         │
             │   ReAct Agent + Llama 3.2       │
             │   (Ollama, local inference)     │
             │                                 │
             │   ChromaDB ←── HNSW search      │
             │   (Safety Manuals, OSHA rules)  │
             └──────────────┬──────────────────┘
                            │
             ┌──────────────▼──────────────────┐
             │       ALERT ENGINE              │
             │  Severity classifier            │
             │  Cooldown / Deduplication       │
             │  WebSocket push                 │
             └──────────────┬──────────────────┘
                            │
             ┌──────────────▼──────────────────┐
             │       FASTAPI BACKEND           │
             │  REST endpoints                 │
             │  WebSocket /ws/events           │
             │  SQLite (incidents, workers)    │
             └──────────────┬──────────────────┘
                            │
             ┌──────────────▼──────────────────┐
             │       REACT DASHBOARD           │
             │  Live Map (Leaflet)             │
             │  Incident Feed (WebSocket)      │
             │  Sensor Charts (Recharts)       │
             │  Worker Status Grid             │
             │  Critical Alert Overlay         │
             └─────────────────────────────────┘
```

---

## Component Descriptions

### 1. Data Ingestion Layer
- **Kafka Producer** (`src/ingestion/kafka_producer.py`): Publishes synthetic or real sensor payloads to Kafka topics at configurable rates.
- **Kafka Consumer** (`src/ingestion/kafka_consumer.py`): Reads from topics and dispatches to handlers via a callback registry.
- **Sensor Simulator** (`src/ingestion/sensor_simulator.py`): Generates labelled synthetic data for testing and training.

### 2. Computer Vision
- **PPEDetector** (`src/vision/ppe_detector.py`): YOLOv8-nano based compliance check; flags `no-helmet`, `no-vest`, `no-gloves`, `no-boots`.
- **FallDetector** (`src/vision/fall_detector.py`): Aspect-ratio heuristic (fast) and YOLOv8-pose keypoint analysis (accurate).
- **FrameProcessor** (`src/vision/frame_processor.py`): Combines both detectors, decodes base64 JPEG Kafka payloads, emits structured incidents.

### 3. Sensor Security
- **SensorAnomalyDetector** (`src/sensor_security/anomaly_detector.py`): XGBoost binary classifier with heuristic fallback.
- **RollingFeatureExtractor** (`src/sensor_security/feature_engineering.py`): Sliding-window statistics (mean, std, delta, z-score).
- **Training script** (`src/sensor_security/train_anomaly_model.py`): Trains on simulated or UCI Gas Sensor Array Drift data.

### 4. Graph Neural Network
- **WorkerGraphBuilder** (`src/gnn/worker_graph.py`): Creates PyTorch Geometric proximity graphs from GPS coordinates.
- **GCNRiskModel / SAGERiskModel** (`src/gnn/gcn_model.py`): Predicts per-worker risk scores considering nearby PPE compliance.

### 5. AI Analysis
- **SafetyKnowledgeBase** (`src/ai_agent/knowledge_base.py`): ChromaDB collection with 8 built-in safety protocol documents.
- **Retriever** (`src/ai_agent/retriever.py`): Semantic HNSW search; tool functions for the ReAct agent.
- **ReActAgent** (`src/ai_agent/react_agent.py`): Multi-step Llama 3.2 reasoning with up to 5 tool-calling steps per incident.

### 6. Alert Engine
- **AlertManager** (`src/alerts/alert_manager.py`): Per-incident cooldown (default 30s), AI analysis trigger for HIGH/CRITICAL, async WebSocket push.
- **SeverityClassifier** (`src/alerts/severity_classifier.py`): Rule-based thresholds for gas, heart rate, PPE, and generic incidents.

### 7. FastAPI Backend
- SQLite + SQLAlchemy Async ORM
- WebSocket `/ws/events` for live dashboard streaming
- Demo mode generates synthetic events when `DEMO_MODE=true`

### 8. React Dashboard
- Built with Vite + React 18 + Tailwind CSS
- `LiveMap`: Leaflet.js with coloured worker markers and zone breakdown
- `IncidentFeed`: Severity-filtered live incident list with AI recommendation disclosure
- `SensorPanel`: Recharts time-series with threshold reference lines and anomaly table
- `WorkerStatus`: Per-worker PPE compliance and vitals grid
- `AlertBanner`: Full-screen critical alert overlay with auto-dismiss (30s)

---

## Data Flow – Incident Processing

```
Kafka Frame → FrameProcessor.process()
    ├── PPEDetector.detect() → violations? → Alert(severity=HIGH)
    └── FallDetector.detect() → falls?     → Alert(severity=CRITICAL)

Kafka Gas → SensorAnomalyDetector.predict()
    └── anomaly? → Alert(severity=GAS_ANOMALY)

Alert → AlertManager.handle_incident()
    ├── Cooldown check (skip duplicate)
    ├── Severity ≥ HIGH → ReActAgent.analyze()
    │       ├── search_safety_knowledge(query)
    │       └── get_evacuation_procedure(zone)
    └── WebSocket broadcast → Dashboard
```
