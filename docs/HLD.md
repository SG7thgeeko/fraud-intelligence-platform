# High-Level Design (HLD)

## 1. System Context
The system interfaces with:
- Payment Gateways (Ingestion of transactions)
- Analysts (Dashboard access for human-in-the-loop review)
- Compliance Data Sources (PDFs, rules loaded into pgvector)

## 2. Core Flows
1. **Transaction Ingestion**: Gateway -> REST API -> RabbitMQ `transaction_events`.
2. **ML Scoring**: Fraud Engine consumes event -> Features Extracted -> ML Inference -> Result published.
3. **Investigation Routing**: If score > threshold -> LangGraph multi-agent flow triggered.
4. **Agent Orchestration**: Supervisor routes to Retrieval (RAG) -> Investigator (LLM) -> Compliance (Rules).
5. **Human Review**: Analyst views markdown report -> Submits Approve/Reject -> Audit Log recorded.

## 3. Data Architecture
- **PostgreSQL**: Relational tables (`transactions`, `audit_trail`).
- **pgvector**: Embeddings for compliance and KYC documents.
- **Redis**: Rate limiting, temporary agent state.
