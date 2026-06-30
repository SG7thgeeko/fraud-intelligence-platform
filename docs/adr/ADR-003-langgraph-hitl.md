# ADR 003: LangGraph for Human-in-the-Loop
## Context
We need a multi-agent system that pauses for human review.
## Decision
Use LangGraph's stateful graphs and checkpointing mechanisms.
## Consequences
Enables complex agent routing and easy implementation of Human-in-the-Loop.