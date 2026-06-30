# Architecture Document

## 1. Overview
The system follows a Modular Monolith architecture, dividing the application into highly cohesive, loosely coupled bounded contexts:
- **Fraud Engine**: Machine learning training, inference, and SHAP explainability.
- **Investigation Platform**: LangGraph multi-agent orchestration, RAG, and PII masking.
- **Platform Layer**: Core infrastructure (database, message bus, websockets, audit).
- **Gateway**: FastAPI entrypoint routing and RBAC.

## 2. Technology Stack
- **Backend**: FastAPI (Python), SQLAlchemy (async), Alembic
- **Database**: PostgreSQL with `pgvector` for RAG, Redis for caching/rate-limiting
- **Messaging**: RabbitMQ (event-driven asynchronous communication)
- **AI/ML**: Scikit-Learn, LightGBM
- **GenAI**: LangChain, LangGraph, Ollama (Llama 3 / Mistral)
- **Frontend**: Angular 18 (Standalone components, RxJS, WebSockets)

## 3. System Components
- **API Gateway**: Exposes REST and WebSocket endpoints.
- **RabbitMQ Bus**: Decouples the fast ML scoring from the slow LLM generation.
- **LangGraph Supervisor**: Routes tasks between Retrieval, Compliance, and Investigator agents.

## 4. Deployment Profiles
Managed via Docker Compose profiles to support local development on constrained hardware (16GB RAM):
- `core`: Postgres, Redis, RabbitMQ
- `ai`: Ollama
- `admin`: PgAdmin, RabbitMQ Management
- `full`: Complete stack
