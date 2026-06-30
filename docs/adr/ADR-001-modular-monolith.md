# ADR 001: Modular Monolith
## Context
We need an architecture that supports enterprise patterns without the operational overhead of microservices.
## Decision
Adopt a Modular Monolith architecture, separating domains into packages (Gateway, Fraud Engine, Investigation) connected via a message bus.
## Consequences
Easy to deploy locally. Requires strict package boundary discipline.