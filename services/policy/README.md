# Policy Service

Evaluates incident recommendations against OPA policy rules before any automated action is executed.

---

## How to Run

### 1. Start OPA Server

OPA must be running before starting the policy service.

From the project root (`SRE_Project/`):

```bash
opa.exe run --server --addr 0.0.0.0:8181 services/policy/reco.rego
```

Verify OPA is up:
```bash
curl http://127.0.0.1:8181/health
```

### 2. Install Dependencies

```bash
cd services/policy
pip install -r requirements.txt
```

### 3. Configure Environment

Edit `services/policy/.env`:
```
OPA_URL=http://127.0.0.1:8181/v1/data/reco
OPA_HEALTH_URL=http://127.0.0.1:8181/health
DATABASE_URL=postgresql://postgres:root@localhost:5432/AI_SRE
```

### 4. Start the Policy Service

```bash
cd services/policy
uvicorn main:app --host 127.0.0.1 --port 8004
```

Swagger UI: http://127.0.0.1:8004/docs

---

## API Endpoints

### `GET /policy/health`
Check if the policy service is running.

```json
{ "status": "ok", "service": "policy-service" }
```

---

### `GET /policy/health-opa`
Check if OPA is reachable.

```json
{
  "opa_url": "http://127.0.0.1:8181/v1/data/reco",
  "health_ok": true,
  "checked_at": "2024-01-15T10:35:00Z"
}
```

---

### `POST /policy/allow`
Check if automated action is allowed for a service based on the latest reasoning output.

**Input:**
```json
{
  "service_name": "api",
  "env": "dev"
}
```

- `env`: `prod` | `staging` | `dev`

**Output:**
```json
{
  "service_name": "api",
  "allow": true,
  "plan": {
    "guardrails": ["require_approval_for_prod_rollbacks"]
  },
  "basis": {
    "reasoning_id": 11,
    "service_name": "api",
    "severity": "P1",
    "diagnosis": "High CPU utilization causing SLO violations",
    "recommended_actions": ["Scale out", "Check logs"],
    "created_at": "2024-01-15T10:30:00Z"
  },
  "checked_at": "2024-01-15T10:35:00Z"
}
```

---

### `POST /policy/validate-action`
Validate a specific action against policy rules.

**Input:**
```json
{
  "service_name": "api",
  "env": "prod",
  "action": {
    "type": "scale.out"
  },
  "approvals": {
    "has_change_ticket": true,
    "oncall_ack": false
  }
}
```

- `action.type`: `scale.out` | `deploy.rollback` | `breaker.open`
- `approvals.has_change_ticket`: required `true` for prod rollback and critical scale-out
- `approvals.oncall_ack`: required `true` for prod circuit breaker

**Output:**
```json
{
  "allow": true,
  "reasons": [],
  "basis": { ... },
  "checked_at": "2024-01-15T10:35:00Z"
}
```

---

### `GET /policy/reasoning/recent?service_name=api&limit=5`
Fetch recent reasoning records for a service.

```json
[
  {
    "id": 11,
    "service_name": "api",
    "severity": "P1",
    "diagnosis": "High CPU utilization",
    "recommended_actions": ["Scale out", "Check logs"],
    "created_at": "2024-01-15T10:30:00Z"
  }
]
```

---

## Policy Rules Summary

| Condition | Decision |
|-----------|----------|
| env is not `prod` | allow |
| diagnosis contains `unauthorized` / `forbidden` / `invalid api key` | deny |
| prod + severity low/info | allow |
| prod + severity moderate + cpu/latency/resource in diagnosis | allow |
| prod rollback without change ticket | deny |
| prod circuit breaker without oncall ack | deny |
| scale.out without cpu/latency/resource in diagnosis | deny |
| critical scale.out in prod without change ticket | deny |

---

## File Structure

```
services/policy/
├── main.py           # FastAPI app entry point
├── routes.py         # API endpoints
├── models.py         # Request/response models
├── opa_engine.py     # OPA HTTP client
├── reco.rego         # OPA policy rules
├── requirements.txt  # Python dependencies
└── .env              # Environment config
```
