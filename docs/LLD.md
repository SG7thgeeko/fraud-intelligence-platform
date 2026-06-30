# Low-Level Design (LLD)

## 1. Database Schema
- **transactions**: `id`, `amount`, `currency`, `timestamp`, `user_id`, `merchant_id`, `fraud_score`, `decision`, `status`
- **audit_trail**: `id`, `job_id`, `transaction_id`, `investigation_report`, `compliance_findings`, `analyst_decision`

## 2. Agent State (LangGraph)
```python
class InvestigationState(TypedDict):
    transaction: dict
    retrieved_docs: list[str]
    compliance_findings: list[str]
    compliance_score: float
    investigation_notes: str
    final_report: str
    decision: str
    errors: list[str]
```

## 3. WebSocket Protocol
- Connected clients mapped by `client_id` in `gateway/websocket/handler.py`.
- Messages sent as JSON: `{ "type": "investigation.progress", "job_id": "...", "stage": "...", "message": "..." }`
