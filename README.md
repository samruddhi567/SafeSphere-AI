# 🛡️ SafeSphere AI — Autonomous Industrial Safety Intelligence

> **Major Project | B.Tech CSE | UPES Dehradun**  
> Real-time, edge-native industrial safety monitoring powered by YOLOv8, XGBoost, RAG + Llama 3.2 ReAct Agent.

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-black?logo=vercel)](https://safe-sphere-ai.vercel.app)
[![GitHub](https://img.shields.io/badge/GitHub-SafeSphere--AI-blue?logo=github)](https://github.com/samruddhi567/SafeSphere-AI)

---

## 🚀 Live Deliverables

| Deliverable | Link |
|---|---|
| 🌐 **Public Deployed App** | https://safe-sphere-ai.vercel.app |
| 📦 **GitHub Repository** | https://github.com/samruddhi567/SafeSphere-AI |

---

## 🎯 What It Does

SafeSphere AI is a production-ready industrial safety system that:

- **Detects PPE violations** (missing helmets, vests) using YOLOv8-nano vision model
- **Detects toxic gas anomalies** using XGBoost classifier trained on **13,910 real UCI sensor samples** (AUC = 0.9976)
- **Detects fallen workers** via pose estimation on camera feeds
- **Generates AI safety recommendations** using Llama 3.2 ReAct Agent + ChromaDB RAG (OSHA protocols)
- **Streams live alerts** via WebSocket to supervisor dashboard
- **Operates fully offline/edge** — no cloud dependency for inference

---

## 🏗️ Architecture

```
┌─────────────────── EDGE LAYER ───────────────────────┐
│  Camera Feeds → YOLOv8-nano PPE/Fall Detector        │
│  Gas Sensors  → XGBoost Anomaly Detector (UCI Data)  │
│  Wearables    → Vitals Monitor (HR, SpO₂)           │
└──────────────────────┬───────────────────────────────┘
                       │ FastAPI WebSocket
┌──────────────────────▼───────────────────────────────┐
│  AI AGENT LAYER                                       │
│  Llama 3.2 ReAct Agent + ChromaDB RAG                │
│  (OSHA 1910 safety protocols embedded)                │
└──────────────────────┬───────────────────────────────┘
                       │ SQLite + WebSocket
┌──────────────────────▼───────────────────────────────┐
│  REACT DASHBOARD (Vercel)                             │
│  Live Map · Incident Feed · Sensor Charts · Workers   │
└──────────────────────────────────────────────────────┘
```

---

## 📊 Real-World Datasets

| Dataset | Source | Size | Used For |
|---|---|---|---|
| **UCI Gas Sensor Array Drift** | [UCI ML Repository](https://archive.ics.uci.edu/dataset/270) | 13,910 samples, 128 features, 10 batches | XGBoost anomaly model training |
| **PPE Detection (Kaggle)** | [Kaggle PPE Dataset](https://www.kaggle.com/datasets/snehilsanyal/construction-site-safety-image-dataset-roboflow) | 901 images, YOLO format, 10 classes | YOLOv8 PPE detection fine-tuning |
| **OSHA Safety Standards** | OSHA 1910 & 1926 standards | 8 documents | ChromaDB RAG knowledge base |

---

## 🤖 AI Components

### 1. XGBoost Sensor Anomaly Detector
- **Dataset**: UCI Gas Sensor Array (Ethanol, Ethylene, Ammonia, Acetaldehyde, Acetone, Toluene)
- **Training**: 11,128 samples, 200 trees, balanced class weights
- **Performance**: ROC-AUC **0.9976**, F1 **0.99** on 2,782 test samples
- **Detects**: Ammonia, Ethylene, Toluene spikes at hazardous concentrations

### 2. YOLOv8-nano PPE Detector
- **Classes**: Hardhat, Mask, NO-Hardhat, NO-Mask, NO-Safety Vest, Person, Safety Cone, Safety Vest, Machinery, Vehicle
- **Dataset**: 901 real construction site images with YOLO-format annotations

### 3. Llama 3.2 ReAct Agent (RAG)
- **Pattern**: ReAct (Reason + Act) with up to 5 reasoning steps
- **Knowledge**: OSHA 1910.135, 1910.151, 1910.120 HAZWOPER embedded in ChromaDB
- **Tools**: `search_safety_knowledge`, `get_evacuation_procedure`, `get_emergency_contacts`

---

## 🛠️ Tech Stack

**Backend** (Python 3.14, FastAPI):
- FastAPI + uvicorn + asyncio WebSocket
- SQLAlchemy async + SQLite (aiosqlite)
- XGBoost + joblib (anomaly detection)
- ChromaDB + sentence-transformers (RAG)
- Ollama + Llama 3.2 (ReAct agent, local)
- Loguru (structured logging)

**Frontend** (React 18 + Vite):
- React 18 + Vite 5
- Tailwind CSS v3
- Recharts (sensor time-series)
- React Leaflet (live worker map)
- Lucide React (icons)
- WebSocket client with auto-reconnect

---

## 🚦 Running Locally

### Prerequisites
- Python 3.11+ with venv
- Node.js 18+
- Ollama (optional, for LLM)

### Quick Start

```bash
# Clone
git clone https://github.com/samruddhi567/SafeSphere-AI.git
cd SafeSphere-AI

# Backend
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt

# Train on real UCI data (optional — pre-trained model included)
python src/sensor_security/train_uci_real.py

# Start API
python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# Frontend (new terminal)
cd dashboard
npm install
npm run dev
# → http://localhost:5173
```

### Environment Variables
Copy `.env.example` to `.env` and configure:
```env
DEMO_MODE=true                        # Uses built-in simulator (no Kafka needed)
DATABASE_URL=sqlite+aiosqlite:///./safesphere.db
YOLO_MODEL=yolov8n.pt
OLLAMA_HOST=http://localhost
OLLAMA_PORT=11434
```

---

## 📁 Project Structure

```
SafeSphere-AI/
├── src/
│   ├── api/              # FastAPI routes, DB, WebSocket
│   │   ├── routes/       # incidents, workers, sensors, dashboard
│   │   ├── db/           # SQLAlchemy ORM models
│   │   └── models/       # Pydantic schemas
│   ├── ai_agent/         # Llama 3.2 ReAct agent + ChromaDB RAG
│   ├── sensor_security/  # XGBoost anomaly detector
│   ├── vision/           # YOLOv8 PPE + fall detection
│   ├── alerts/           # Alert manager + severity classifier
│   ├── gnn/              # PyG GNN worker graph
│   └── ingestion/        # Kafka producer/consumer + simulator
├── dashboard/            # React 18 frontend
│   ├── src/
│   │   ├── components/   # Header, Sidebar, Overview, LiveMap, ...
│   │   ├── hooks/        # useWebSocket
│   │   └── services/     # api.js, mockData.js
│   └── vercel.json
├── data/
│   ├── images/           # PPE dataset (YOLO format)
│   ├── labels/           # Annotation files
│   └── gas+sensor+.../   # UCI batch1-10.dat
├── models/
│   └── xgboost_anomaly.pkl  # Trained on real UCI data
├── requirements.txt
└── README.md
```

---

## 🔐 Security Practices

- No secrets in source code — all via `.env`
- CORS origin whitelist (not `*`)
- SQL injection proof — SQLAlchemy ORM with parameterized queries
- Input validation via Pydantic schemas
- `.gitignore` excludes venv, `.env`, model weights, datasets

---

## 👩‍💻 Author

**Samruddhi Ronge**  
B.Tech Computer Science Engineering  
UPES Dehradun
