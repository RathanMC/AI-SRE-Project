# SRE Alert System - Services

## 🎯 System Overview

The SRE Alert System is a microservices-based incident management platform that monitors service health, evaluates SLOs, aggregates context, provides AI-powered incident analysis, and enforces policy-based controls.

**Data Flow:** Observability → SLO Evaluation → Context Aggregation → AI Reasoning → Policy Evaluation → Alerts

---

## ⚠️ IMPORTANT - NETWORK REQUIREMENT FOR REASONING SERVICE

> **🔴 CRITICAL: The Reasoning Service (Port 8003) requires a personal hotspot or external network to function. The work network will BLOCK Groq API responses, causing 400/403 errors.**
>
> **Solution:** Before running the Reasoning Service, connect to your personal mobile hotspot or use a VPN. This is required for the Groq LLM API calls to work properly.
>
> **Affected Service:** Reasoning Service (Port 8003) only. Other services (Observability, SLO, Context, Policy) work fine on work network.

---

## 📋 Services Overview

| Service | Port | Description |
|---------|------|-------------|
| **Observability** | 8000 | Monitors metrics (CPU, error rate, latency) and creates incidents |
| **SLO** | 8001 | Evaluates SLO violations and computes aggregate metrics |
| **Context** | 8002 | Aggregates incident data and sends to reasoning service |
| **Reasoning** | 8003 | Uses Groq LLM to analyze incidents and provide recommendations |
| **Policy** | 8004 | Evaluates recommendations against policy rules using OPA |

---

## 🚀 Quick Start

### 1. Install OPA (Open Policy Agent)

**Windows PowerShell:**
```powershell
Invoke-WebRequest -Uri "https://openpolicyagent.org/downloads/latest/opa_windows_amd64.exe" -OutFile "opa.exe"
```

### 2. Start OPA Server

```powershell
.\opa.exe run --server --addr 127.0.0.1:8181
```

### 3. Install Dependencies
```bash
cd services
pip install -r observability/requirements.txt
pip install -r slo/requirements.txt
pip install -r context/requirements.txt
pip install -r reasoning/requirements.txt
pip install -r policy/requirements.txt
```

### 4. Start All Services (in separate terminals)
```bash
# Terminal 1 - Observability Service
cd services\observability
uvicorn main:app --port 8000 --reload

# Terminal 2 - SLO Service
cd services\slo
uvicorn main:app --port 8001 --reload

# Terminal 3 - Context Service
cd services\context
uvicorn main:app --port 8002 --reload

# Terminal 4 - Reasoning Service
cd services\reasoning
uvicorn main:app --port 8003 --reload

# Terminal 5 - Policy Service
cd services\policy
uvicorn main:app --port 8004 --reload
```

### 5. Run Tests
```bash
cd services
python test_service.py
```

---

## 📊 Service Details

### 1️⃣ OBSERVABILITY SERVICE (Port 8000)

**What it does:** Monitors real-time metrics and creates incidents when thresholds are exceeded.

#### Input
```json
{
  "service": "string",        // Service name
  "cpu": "float",             // CPU usage percentage (0-100)
  "error_rate": "float",      // Error rate (0-1)
  "latency_ms": "float"       // Latency in milliseconds
}
```

#### Example Input
```json
{
  "service": "payment-api",
  "cpu": 95.0,
  "error_rate": 0.12,
  "latency_ms": 3500.0
}
```

#### Output
```json
{
  "incident_id": "integer",   // Unique incident ID
  "severity": "string",       // P1, P2, or P3
  "message": "string"         // Confirmation message
}
```

#### Example Output
```json
{
  "incident_id": 1,
  "severity": "P1",
  "message": "Incident #1 created for payment-api"
}
```

#### Severity Calculation
- **P1 (Critical):** CPU > 90% OR Error Rate > 10% OR Latency > 3000ms
- **P2 (High):** CPU > 70% OR Error Rate > 5% OR Latency > 1500ms
- **P3 (Normal):** CPU ≤ 70% AND Error Rate ≤ 5% AND Latency ≤ 1500ms

#### Endpoint
```
POST /observe
GET /health
```

---

### 2️⃣ SLO SERVICE (Port 8001)

**What it does:** Evaluates SLO violations and computes aggregate metrics for incidents.

#### Input
```json
{
  "service_name": "string",           // Service name
  "lookback_seconds": "integer"       // Time window (default: 3600)
}
```

#### Example Input
```json
{
  "service_name": "payment-api",
  "lookback_seconds": 3600
}
```

#### Output
```json
{
  "service_name": "string",           // Service name
  "evaluations_created": "integer",   // Number of SLO evaluations
  "aggregate_posted": "boolean",      // Whether data was sent to context service
  "aggregate_preview": {              // Preview of aggregated metrics
    "service_name": "string",
    "window_seconds": "integer",
    "metrics": {
      "avg_cpu": "float",
      "avg_error_rate": "float",
      "avg_latency_ms": "float"
    },
    "slo": {
      "latency_threshold_ms": "integer",
      "error_rate_threshold": "float"
    }
  }
}
```

#### Endpoint
```
POST /sync-and-aggregate
GET /health
```

---

### 3️⃣ CONTEXT SERVICE (Port 8002)

**What it does:** Aggregates incident data from multiple sources and prepares context for AI analysis.

#### Input
```json
{
  "service_name": "string",           // Service name
  "lookback_seconds": "integer"       // Time window (default: 3600)
}
```

#### Example Input
```json
{
  "service_name": "payment-api",
  "lookback_seconds": 3600
}
```

#### Output
```json
{
  "service_name": "string",           // Service name
  "total_incidents": "integer",       // Total incidents in window
  "latest_severity": "string",        // Latest incident severity
  "latest_cpu": "float",              // Latest CPU usage
  "latest_error_rate": "float",       // Latest error rate
  "latest_latency_ms": "float",       // Latest latency
  "slo_violations": "integer",        // Number of SLO violations
  "slo_status": "string",             // SLO status (violation/ok)
  "slo_severity": "string",           // SLO severity level
  "summary": "string",                // Human-readable summary
  "context_sent_to_reasoning": "boolean"  // Whether sent to reasoning service
}
```

#### Endpoint
```
POST /aggregate
GET /health
```

---

### 4️⃣ REASONING SERVICE (Port 8003)

**What it does:** Uses Groq LLM to analyze incidents and provide AI-powered diagnosis and recommendations.

#### Input
```json
{
  "service_name": "string",           // Service name
  "total_incidents": "integer",       // Total incidents
  "latest_severity": "string",        // Latest severity
  "latest_cpu": "float",              // Latest CPU
  "latest_error_rate": "float",       // Latest error rate
  "latest_latency_ms": "float",       // Latest latency
  "slo_violations": "integer",        // SLO violations count
  "slo_status": "string",             // SLO status
  "slo_severity": "string",           // SLO severity
  "summary": "string"                 // Incident summary
}
```

#### Output
```json
{
  "service_name": "string",               // Service name
  "severity": "string",                   // Incident severity
  "diagnosis": "string",                  // AI-generated diagnosis
  "recommended_actions": ["string"],      // List of recommended actions
  "slack_sent": "boolean"                 // Whether Slack alert was sent
}
```

#### Endpoint
```
POST /reason
GET /health
```

---

### 5️⃣ POLICY SERVICE (Port 8004)

**What it does:** Evaluates recommendations against organizational policies using Open Policy Agent (OPA).

#### Input
```json
{
  "service_name": "string",           // Service name
  "env": "string",                    // Environment (prod, staging, dev)
  "reasoning_id": "integer"           // Optional: specific reasoning record ID
}
```

#### Example Input
```json
{
  "service_name": "payment-api",
  "env": "prod",
  "reasoning_id": 5
}
```

#### Output
```json
{
  "service_name": "string",           // Service name
  "allow": "boolean",                 // Policy decision
  "plan": {                           // Guardrails to apply
    "guardrails": ["string"]
  },
  "basis": {                          // Reasoning data used
    "reasoning_id": "integer",
    "service_name": "string",
    "severity": "string",
    "diagnosis": "string",
    "recommended_actions": ["string"],
    "created_at": "string"
  },
  "checked_at": "string"              // Timestamp of check
}
```

#### Example Output
```json
{
  "service_name": "payment-api",
  "allow": true,
  "plan": {
    "guardrails": [
      "require_approval_for_prod_rollbacks",
      "block_auto_execution_security"
    ]
  },
  "basis": {
    "reasoning_id": 5,
    "service_name": "payment-api",
    "severity": "P1",
    "diagnosis": "High CPU utilization indicates resource exhaustion",
    "recommended_actions": ["Scale up instances", "Check logs"],
    "created_at": "2024-01-15T10:30:00Z"
  },
  "checked_at": "2024-01-15T10:35:00Z"
}
```

#### Endpoints
```
GET /policy/health-opa
POST /policy/allow
POST /policy/validate-action
GET /policy/reasoning/recent
GET /policy/health
```

---

## 🧪 Testing Utilities

### test_models.py (Reasoning Service)

**Purpose:** Tests all available Groq LLM models to find which ones work with your API key.

**Location:** `services/reasoning/test_models.py`

**How to run:**
```bash
cd services/reasoning
python test_models.py
```

---

### test_service.py (Integration Tests)

**Purpose:** Integration test suite for all 5 services.

**Location:** `services/test_service.py`

**⚠️ IMPORTANT: You MUST start all 5 services FIRST before running tests**

**Step-by-Step Instructions:**

**Step 1: Open 5 separate Command Prompt windows and start each service**

**Command Prompt Window 1 - Observability Service (Port 8000):**
```cmd
cd services\observability
uvicorn main:app --port 8000 --reload
```

**Command Prompt Window 2 - SLO Service (Port 8001):**
```cmd
cd services\slo
uvicorn main:app --port 8001 --reload
```

**Command Prompt Window 3 - Context Service (Port 8002):**
```cmd
cd services\context
uvicorn main:app --port 8002 --reload
```

**Command Prompt Window 4 - Reasoning Service (Port 8003):**
```cmd
cd services\reasoning
uvicorn main:app --port 8003 --reload
```

**Command Prompt Window 5 - Policy Service (Port 8004):**
```cmd
cd services\policy
uvicorn main:app --port 8004 --reload
```

**Step 2: Verify all services are running**

You should see messages like:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete
```

Repeat for all 5 windows. Wait until all services show "Application startup complete".

**Step 3: Open a 6th Command Prompt window and run the tests**

```cmd
cd services
python test_service.py
```

---

## 🔧 Configuration

### Environment Variables

**observability/.env**
```
DATABASE_URL=postgresql://user:password@localhost:5432/ai_sre
CONTEXT_SERVICE_URL=http://localhost:8002
```

**slo/.env**
```
DATABASE_URL=postgresql://user:password@localhost:5432/ai_sre
CONTEXT_SERVICE_URL=http://localhost:8002
DEFAULT_LATENCY_SLO_MS=1000
DEFAULT_ERROR_RATE_SLO=0.05
```

**context/.env**
```
DATABASE_URL=postgresql://user:password@localhost:5432/ai_sre
REASONING_SERVICE_URL=http://localhost:8003
```

**reasoning/.env**
```
GROQ_API_KEY=<your_groq_api_key>
GROQ_MODEL=llama-3.1-8b-instant
DATABASE_URL=postgresql://user:password@localhost:5432/ai_sre
```

**policy/.env**
```
OPA_URL=http://127.0.0.1:8181/v1/data/reco
OPA_HEALTH_URL=http://127.0.0.1:8181/health
DATABASE_URL=postgresql://user:password@localhost:5432/ai_sre
```

---

## 📊 Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    INCIDENT DETECTION                        │
│                  (Observability Service)                     │
│                        Port 8000                             │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                   SLO EVALUATION                             │
│                    (SLO Service)                             │
│                      Port 8001                               │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                 CONTEXT AGGREGATION                          │
│                  (Context Service)                           │
│                      Port 8002                               │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                  AI REASONING & ANALYSIS                     │
│                 (Reasoning Service)                          │
│                      Port 8003                               │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                  POLICY EVALUATION                           │
│                  (Policy Service)                            │
│                      Port 8004                               │
│              (OPA Policy Engine)                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 🗄️ Database Schema

```sql
-- Incidents table
CREATE TABLE incidents (
  id SERIAL PRIMARY KEY,
  service VARCHAR(255),
  severity VARCHAR(10),
  status VARCHAR(20),
  cpu FLOAT,
  error_rate FLOAT,
  latency_ms FLOAT,
  created_at TIMESTAMP DEFAULT NOW()
);

-- SLO Evaluations table
CREATE TABLE slo_evaluations (
  id SERIAL PRIMARY KEY,
  service_name VARCHAR(255),
  slo_status VARCHAR(20),
  severity VARCHAR(20),
  created_at TIMESTAMP DEFAULT NOW()
);

-- Reasoning Output table
CREATE TABLE reasoning_output (
  id SERIAL PRIMARY KEY,
  service_name VARCHAR(255),
  severity VARCHAR(10),
  diagnosis TEXT,
  recommended_actions JSONB,
  created_at TIMESTAMP DEFAULT NOW()
);
```

---

## 🐛 Troubleshooting

### OPA not responding
- Verify OPA is running: `http://127.0.0.1:8181/health`
- Check OPA_URL in policy/.env
- Ensure policy is loaded

### Service won't start
- Check if port is already in use: `netstat -ano | findstr :8000`
- Verify all dependencies are installed
- Check `.env` file exists and has correct values

### Database connection error
- Verify PostgreSQL is running
- Check `DATABASE_URL` in `.env` is correct
- Run `python ../setup_db.py` to create tables

### Groq API 400 error
- Run `python test_models.py` to check API key and available models
- Update `GROQ_MODEL` in `.env` with a working model
- Verify API key is valid at https://console.groq.com/keys

---

## 📦 Dependencies

All services use:
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `asyncpg` - PostgreSQL async driver
- `httpx` - Async HTTP client
- `pydantic` - Data validation
- `python-dotenv` - Environment variables
- `sqlalchemy` - ORM

Reasoning service additionally uses:
- `requests` - HTTP client for Groq API

Policy service additionally uses:
- `httpx` - For OPA communication

---

## 📝 API Health Checks

All services have a `/health` endpoint:

```bash
curl http://localhost:8000/health
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
curl http://localhost:8004/health
```

Expected response:
```json
{"status": "ok"}
```

---

## 🚀 Performance Notes

- Observability: ~50ms per request
- SLO Service: ~200ms per request
- Context Service: ~150ms per request
- Reasoning Service: ~2-4 seconds (includes LLM call)
- Policy Service: ~100-200ms (includes OPA evaluation)
- **Total end-to-end latency:** ~3-6 seconds

---

## 📚 Additional Resources

- [Groq API Documentation](https://console.groq.com/docs)
- [Open Policy Agent Documentation](https://www.openpolicyagent.org/docs/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Pydantic Documentation](https://docs.pydantic.dev/)

---

## 📄 License

This project is part of the SRE Alert System.
