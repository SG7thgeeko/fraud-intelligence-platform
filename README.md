# 🛡️ Hybrid Financial Fraud Detection & Intelligent Context Audit System

> **Enterprise-grade AI/ML + GenAI + RAG + Multi-Agent fraud detection platform**

[![Architecture](https://img.shields.io/badge/Architecture-Modular%20Monolith-blue)]()
[![ML](https://img.shields.io/badge/ML-Random%20Forest%20%7C%20XGBoost%20%7C%20LightGBM-orange)]()
[![LLM](https://img.shields.io/badge/LLM-Ollama%20%28Local%29-green)]()
[![RAG](https://img.shields.io/badge/RAG-Hybrid%20Dense%20%2B%20BM25-purple)]()
[![Agents](https://img.shields.io/badge/Agents-LangGraph%20Multi--Agent-red)]()

---

## 📋 Overview

This system detects financial fraud using a two-tier intelligence pipeline:

**Tier 1 — ML Fraud Scoring**: Classifies transactions in milliseconds using Random Forest / XGBoost / LightGBM with SHAP explainability.

**Tier 2 — AI Investigation**: High-risk transactions trigger a LangGraph multi-agent workflow that retrieves evidence from a hybrid RAG knowledge base, performs PII-safe LLM analysis, validates compliance, generates investigation reports, and pauses for human analyst review.

### Key Features
- ✅ Real-time fraud scoring with ML + SHAP explanations
- ✅ Hybrid RAG (pgvector dense search + BM25 keyword)
- ✅ LangGraph multi-agent investigation (5 agents + HITL)
- ✅ Privacy by Design — RESTRICTED PII never reaches the LLM
- ✅ Event-driven architecture with RabbitMQ
- ✅ WebSocket real-time notifications
- ✅ Angular analyst dashboard with Apache ECharts
- ✅ Docker Compose with development profiles

---

## 🏗️ Architecture

```
Angular (Analyst Dashboard)
        │ REST + WebSocket
        ▼
FastAPI (API Gateway)
        │ Events
        ▼
RabbitMQ (Event Bus)
    │           │
    ▼           ▼
Fraud Engine   Investigation Platform
(ML + SHAP +   (RAG + LangGraph +
 Decision)      PII + LangGraph +
                Compliance + HITL)
    │           │
    └─────┬─────┘
          ▼
    PostgreSQL + pgvector + Redis
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- Node.js 20+
- Docker Desktop (with WSL2 configured — see Section: WSL2 Setup)
- Git

### 1. Clone and Configure

```powershell
git clone <repo-url>
cd RAG-P1
copy .env.example .env
# Edit .env with your passwords (see .env.example for all options)
```

### 2. WSL2 Memory Configuration (Required)

Create `C:\Users\<YourName>\.wslconfig`:
```ini
[wsl2]
memory=8GB
processors=12
swap=8GB
localhostForwarding=true
```

Also configure Docker Desktop: **Settings → Resources → Advanced**: Memory = 8 GB, CPU = 10.

### 3. Create Python Virtual Environment

```powershell
python -m venv .venv
.venv\Scripts\pip install -r backend\requirements.txt
```

### 4. Start Core Infrastructure

```powershell
.\scripts\dev-core.ps1
# Starts: PostgreSQL + Redis + RabbitMQ
```

### 5. Seed the Database

```powershell
.\scripts\seed.ps1
```

### 6. Train ML Models

```powershell
.\scripts\train.ps1
# Trains RF, XGBoost, LightGBM and promotes best model
```

### 7. Start the Backend

```powershell
cd backend
..\.venv\Scripts\uvicorn.exe app.gateway.main:app --reload --port 8000
```

### 8. Start the Frontend

```powershell
cd frontend
npm start
# → http://localhost:4200
```

### 9. Login

Navigate to `http://localhost:4200` and login with:
- Email: `admin@fraudsystem.local`
- Password: `AdminPassword123!`

---

## 🐳 Docker Compose Profiles

| Command | Services Started | Use When |
|---------|-----------------|----------|
| `.\scripts\dev-core.ps1` | PostgreSQL + Redis + RabbitMQ | API / general backend |
| `.\scripts\dev-ai.ps1` | PostgreSQL + Ollama | RAG / LLM development |
| `.\scripts\dev-admin.ps1` | PostgreSQL + pgAdmin | DB inspection |
| `.\scripts\dev-full.ps1` | Everything | Demo / E2E testing |
| `docker compose down` | — | Stop everything |

---

## 📁 Project Structure

```
RAG-P1/
├── backend/               # Python FastAPI application
│   └── app/
│       ├── gateway/       # FastAPI routes + auth + WebSocket
│       ├── fraud_engine/  # ML + SHAP + decision engine
│       ├── investigation/ # RAG + PII + LangGraph agents
│       ├── platform/      # Database + messaging + logging
│       └── shared/        # ORM models + exceptions
├── frontend/              # Angular 18 analyst dashboard
├── config/                # YAML configuration (all thresholds)
├── prompts/               # Jinja2 LLM prompt templates
├── scripts/               # PowerShell developer scripts
├── models/                # Trained ML model files + registry
├── data/                  # Training data + compliance docs
├── docs/                  # Architecture + API documentation
└── docker-compose.yml     # Multi-profile infrastructure
```

---

## 🔌 API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/auth/login` | POST | Authenticate and get JWT token |
| `/api/v1/auth/me` | GET | Current user profile |
| `/api/v1/transactions/score` | POST | Submit transaction for fraud scoring |
| `/api/v1/transactions/{id}` | GET | Get transaction details + SHAP |
| `/api/v1/investigations/{id}` | GET | Get investigation report |
| `/api/v1/investigations/{id}/review` | POST | Submit analyst APPROVE/REJECT/ESCALATE |
| `/api/v1/audit/` | GET | Audit trail with lineage |
| `/api/v1/monitoring/stats` | GET | System metrics |
| `/ws/{client_id}` | WebSocket | Real-time analyst notifications |
| `/api/docs` | GET | Swagger UI |
| `/health` | GET | Health check |

---

## 🤖 LLM Configuration

Edit `config/llm.yaml` to switch models without code changes:

```yaml
llm:
  provider: ollama
  ollama:
    model: qwen2.5:7b-instruct-q4_K_M  # Daily development
    # model: phi4-mini                  # Fast iteration
    # model: llama3.1:8b               # Quality benchmark
```

**First run** (downloads model ~4.5 GB):
```powershell
.\scripts\dev-ai.ps1
# Automatically pulls the configured model
```

---

## 📊 Evaluation Metrics

The system tracks 13 evaluation metrics across 4 categories:

**ML Metrics**: ROC-AUC, F1-Score, Precision@K, Recall@K
**RAG Metrics**: Precision@K, Recall@K, MRR, NDCG
**Agent Metrics**: Task completion rate, Human override rate
**System Metrics**: End-to-end latency, Queue wait time, Agent execution time

---

## 🔒 Security Design

- JWT authentication with role-based access (fraud_analyst | compliance | admin)
- **Privacy by Design**: RESTRICTED PII (Aadhaar, PAN, card numbers) is detected and masked before any LLM invocation
- All PII masking is logged (without the original value) for compliance audit
- Compliance validation agent verifies PII-free context before LLM call
- Full data lineage in audit_trail table from transaction → final decision

---

## 📖 Documentation

| Document | Description |
|----------|-------------|
| [implementation_plan.md](docs/ARCHITECTURE.md) | Frozen architecture design |
| [docs/HLD.md](docs/HLD.md) | High-Level Design |
| [docs/LLD.md](docs/LLD.md) | Low-Level Design + sequence diagrams |
| [docs/API.md](docs/API.md) | API reference |
| [docs/adr/](docs/adr/) | Architecture Decision Records |

---

## 🛠️ Development Workflow

```powershell
# Day start
.\scripts\dev-core.ps1
cd backend; ..\.venv\Scripts\uvicorn.exe app.gateway.main:app --reload
cd frontend; npm start

# Working on RAG/LLM
.\scripts\dev-ai.ps1

# End of day
docker compose down
```

---

*Built as a portfolio project demonstrating enterprise AI/ML engineering patterns: modular monolith, event-driven architecture, hybrid RAG, LangGraph HITL, and privacy-preserving AI.*
