# SafeSphere AI 🛡️
### Autonomous Industrial Safety and Threat Intelligence Platform

SafeSphere AI is an intelligent safety monitoring system for high-risk industrial environments (mines, construction sites, chemical plants, oil refineries, defense installations). It integrates camera feeds, IoT sensor data, and worker vitals into a unified AI-powered hazard detection and alerting platform.

---

## 🏗️ Architecture Overview

```
Data Sources (Cameras | IoT Sensors | GPS | Heart Rate)
        ↓
Apache Kafka  ──── Message Streaming ────
        ↓
Apache Flink  ──── Real-Time Processing ─
   ├── YOLOv8-nano     → PPE & Fall Detection
   ├── XGBoost         → Sensor Anomaly Detection
   └── GCN/GraphSAGE  → Worker-Helmet Relationship Graph
        ↓
AI Analysis Layer
   └── ReAct Agent (Llama 3.2) + ChromaDB (Safety Knowledge)
        ↓
FastAPI Backend (REST + WebSocket)
        ↓
React Dashboard (Supervisor UI)
```

---

## 📁 Project Structure

```
Major_project/
├── src/
│   ├── ingestion/          # Kafka producer/consumer, sensor simulator
│   ├── vision/             # YOLOv8-nano PPE & fall detection
│   ├── sensor_security/    # XGBoost anomaly detection
│   ├── gnn/                # Graph Neural Network (GCN/GraphSAGE)
│   ├── ai_agent/           # Llama 3.2 ReAct agent + ChromaDB KB
│   ├── alerts/             # Alert manager & severity classifier
│   ├── api/                # FastAPI backend
│   └── tests/              # Unit & integration tests
├── dashboard/              # React + Vite + Tailwind frontend
├── docs/                   # Architecture, deployment, dataset docs
├── docker-compose.yml      # Kafka, Flink, ChromaDB, FastAPI
├── requirements.txt
└── .env.example
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker & Docker Compose
- [Ollama](https://ollama.ai) with `llama3.2` pulled

### 1. Clone & Setup Environment
```bash
git clone <repo-url>
cd Major_project
cp .env.example .env
# Edit .env with your configuration
```

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Start Infrastructure (Kafka, ChromaDB)
```bash
docker-compose up -d
```

### 4. Pull Llama 3.2 via Ollama
```bash
ollama pull llama3.2
```

### 5. Initialize Knowledge Base
```bash
python -m src.ai_agent.knowledge_base
```

### 6. Train Sensor Anomaly Model
```bash
python -m src.sensor_security.train_anomaly_model
```

### 7. Start FastAPI Backend
```bash
uvicorn src.api.main:app --reload --port 8000
```

### 8. Start Dashboard
```bash
cd dashboard
npm install
npm run dev
```

### 9. Start Data Ingestion
```bash
python -m src.ingestion.kafka_producer
```

---

## 🔑 Key Technologies

| Component | Technology |
|---|---|
| Computer Vision | YOLOv8-nano (Ultralytics) |
| Sensor Security | XGBoost |
| Graph Modeling | PyTorch Geometric (GraphSAGE) |
| AI Reasoning | Llama 3.2 via Ollama (ReAct) |
| Knowledge Base | ChromaDB + HNSW |
| Streaming | Apache Kafka |
| Backend API | FastAPI + SQLite |
| Dashboard | React + Vite + Tailwind + Recharts + Leaflet |
| Infrastructure | Docker Compose |

---

## 📊 Datasets

1. **Roboflow Construction PPE Dataset** – annotated images for YOLOv8-nano training
2. **UCI Gas Sensor Array Drift Dataset** – gas sensor readings for XGBoost anomaly detection

See [`docs/datasets.md`](docs/datasets.md) for download and preparation instructions.

---

## 🧪 Running Tests

```bash
pytest src/tests/ -v --tb=short
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/incidents` | List all incidents |
| GET | `/api/workers` | Worker status & positions |
| GET | `/api/sensors` | Sensor readings & anomalies |
| GET | `/api/dashboard/summary` | Aggregated stats |
| WS | `/ws/events` | Live event stream |

Full reference: [`docs/api_reference.md`](docs/api_reference.md)

---

## ⚠️ Limitations

- High hardware requirements for edge deployment
- XGBoost model requires periodic retraining as sensor drift occurs
- Harsh industrial environments may affect camera/sensor reliability
- Worker health & location data must be protected via access controls

---

## 🔮 Future Scope

- Additional sensor types (radiation, vibration, noise)
- Automated emergency-response integrations (fire suppression, evacuation alerts)
- Federated learning across multiple sites
- Mobile app for workers

---

## 📄 License

MIT License. See [LICENSE](LICENSE) for details.
