# API Documentation

## Authentication
`POST /api/v1/auth/login`
- Body: `username`, `password` (OAuth2 password flow)
- Returns: `access_token`

## Transactions
`GET /api/v1/transactions/`
- Query Params: `limit`, `decision`, `status`
- Returns: List of transactions.

`POST /api/v1/transactions/`
- Body: Transaction payload
- Returns: Enqueued confirmation and immediate ML score if synchronous.

## Investigations
`GET /api/v1/investigations/{id}`
- Returns: Full audit trail including AI report, compliance score, and analyst notes.

`POST /api/v1/investigations/{id}/review`
- Body: `decision` (APPROVE, REJECT, ESCALATE), `notes`
- Action: Triggers `review.submitted` event.

## Monitoring
`GET /api/v1/monitoring/stats`
- Returns: Aggregate system metrics.

## WebSocket
`ws://localhost:8000/ws/{client_id}?role={role}`
- Action: Connects client for real-time `investigation.progress` and `notification` events.
