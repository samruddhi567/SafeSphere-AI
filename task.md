# SafeSphere AI – Build Tasks

## Phase 1: Root & Configuration
- [x] README.md
- [x] requirements.txt
- [x] docker-compose.yml
- [x] .env.example
- [x] pyproject.toml

## Phase 2: Data Ingestion (`src/ingestion/`)
- [x] kafka_producer.py
- [x] kafka_consumer.py
- [x] sensor_simulator.py

## Phase 3: Computer Vision (`src/vision/`)
- [x] ppe_detector.py
- [x] fall_detector.py
- [x] frame_processor.py

## Phase 4: Sensor Security (`src/sensor_security/`)
- [x] anomaly_detector.py
- [x] train_anomaly_model.py
- [x] feature_engineering.py

## Phase 5: GNN (`src/gnn/`)
- [x] worker_graph.py
- [x] gcn_model.py

## Phase 6: AI Agent & Knowledge Base (`src/ai_agent/`)
- [x] react_agent.py
- [x] knowledge_base.py
- [x] retriever.py
- [x] prompts.py

## Phase 7: Alert Engine (`src/alerts/`)
- [x] alert_manager.py
- [x] severity_classifier.py

## Phase 8: FastAPI Backend (`src/api/`)
- [x] main.py
- [x] routes/incidents.py
- [x] routes/workers.py
- [x] routes/sensors.py
- [x] routes/dashboard.py
- [x] models/schemas.py
- [x] db/database.py

## Phase 9: React Dashboard (`dashboard/`)
- [x] package.json + vite.config
- [x] App.jsx + main.jsx
- [x] components/LiveMap.jsx
- [x] components/IncidentFeed.jsx
- [x] components/SensorPanel.jsx
- [x] components/WorkerStatus.jsx
- [x] components/AlertBanner.jsx
- [x] components/Sidebar.jsx
- [x] components/Header.jsx
- [x] hooks/useWebSocket.js
- [x] services/api.js
- [x] index.css

## Phase 10: Tests (`src/tests/`)
- [x] test_anomaly_detector.py
- [x] test_alert_severity.py
- [x] test_api.py

## Phase 11: Docs
- [x] docs/architecture.md
- [x] docs/edge_deployment.md
- [x] docs/datasets.md
- [x] docs/api_reference.md
