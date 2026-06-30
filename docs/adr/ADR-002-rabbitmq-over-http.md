# ADR 002: RabbitMQ for Asynchronous Flows
## Context
LangGraph evaluation takes 30-90 seconds. HTTP blocking is unacceptable.
## Decision
Use RabbitMQ to decouple fast ML ingestion from slow LLM orchestration.
## Consequences
Requires message bus infrastructure, but provides resilience and decoupling.