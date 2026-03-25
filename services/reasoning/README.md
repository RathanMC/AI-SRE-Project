# Reasoning Service

## ⚠️ IMPORTANT - NETWORK REQUIREMENT

> **🔴 CRITICAL: You MUST use a personal hotspot or external network to run this service. The work network will BLOCK Groq API responses. This will cause 400/403 errors.**
>
> **Solution:** Connect to your personal mobile hotspot or use a VPN before running the reasoning service.

---

## Overview
The Reasoning Service is an AI-powered incident analysis component of the SRE Alert System. It uses the Groq LLM API to analyze incident data and provide intelligent diagnosis and recommended actions for service incidents.

## What It Does
- Receives aggregated incident data from the Context Service
- Sends incident summary to Groq LLM for AI-powered analysis
- Extracts structured diagnosis and recommended actions from LLM response
- Stores reasoning output in the database
- Returns analysis results to be used for alerting and escalation

## Architecture

```
Request → /reason endpoint → Groq LLM API → Parse JSON → Store in DB → Response
```

## Input

### Request Model: `ReasonRequest`
```json
{
  "service_name": "string",           // Name of the service
  "total_incidents": "integer",       // Total incidents in lookback period
  "latest_severity": "string",        // Latest incident severity (P1, P2, P3)
  "latest_cpu": "float",              // Latest CPU usage percentage
  "latest_error_rate": "float",       // Latest error rate (0-1)
  "latest_latency_ms": "float",       // Latest latency in milliseconds
  "slo_violations": "integer",        // Number of SLO violations
  "slo_status": "string",             // SLO status (violation/ok)
  "slo_severity": "string",           // SLO severity level
  "summary": "string"                 // Human-readable incident summary
}
```

### Example Input
```json
{
  "service_name": "payment-api",
  "total_incidents": 11,
  "latest_severity": "P1",
  "latest_cpu": 96.0,
  "latest_error_rate": 0.15,
  "latest_latency_ms": 350.0,
  "slo_violations": 11,
  "slo_status": "violation",
  "slo_severity": "SEV-1",
  "summary": "Service payment-api has 11 incidents. Latest severity P1. CPU: 96.0%, Error Rate: 0.15, Latency: 350ms. SLO violations: 11 (SEV-1)."
}
```

## Output

### Response Model: `ReasonResponse`
```json
{
  "service_name": "string",              // Service name (echoed from request)
  "severity": "string",                  // Incident severity
  "diagnosis": "string",                 // AI-generated diagnosis
  "recommended_actions": ["string"],     // List of recommended actions
  "slack_sent": "boolean"                // Whether Slack alert was sent
}
```

### Example Output
```json
{
  "service_name": "payment-api",
  "severity": "P1",
  "diagnosis": "High CPU utilization (96%) combined with elevated error rate (15%) indicates resource exhaustion or memory leak in payment processing service",
  "recommended_actions": [
    "Scale up payment-api instances immediately",
    "Check for memory leaks in recent deployments",
    "Review database connection pool settings",
    "Monitor error logs for specific failure patterns"
  ],
  "slack_sent": false
}
```

## API Endpoints

### POST `/reason`
Analyzes incident data and returns AI-powered diagnosis and recommendations.

**Request:** `ReasonRequest` (JSON body)
**Response:** `ReasonResponse` (JSON)
**Status Codes:**
- `200`: Success
- `400`: Invalid request
- `500`: Server error

### GET `/health`
Health check endpoint.

**Response:**
```json
{
  "status": "ok"
}
```

## File Structure

| File | Purpose |
|------|---------|
| `main.py` | FastAPI application setup |
| `routes.py` | API endpoint definitions |
| `models.py` | Pydantic request/response models |
| `llm_client.py` | Groq API client for LLM calls |
| `slack_alert.py` | Slack notification integration |
| `test_models.py` | Model testing utility |
| `requirements.txt` | Python dependencies |
| `.env` | Environment variables |

## test_models.py

### Purpose
Tests all available Groq LLM models to find which ones are working with your API key.

### What It Does
1. Iterates through a list of available Groq models
2. Sends a test request to each model
3. Reports which models work and which fail
4. Recommends the best model to use in `.env`

### Available Models Tested
- `gemma2-9b-it`
- `llama-3.1-8b-instant`
- `llama3-8b-8192`
- `llama-3.3-70b-versatile`
- `mixtral-8x7b-32768`

### How to Run
```bash
cd services/reasoning
python test_models.py
```

### Example Output
```
==================================================
Testing all Groq models...
API Key starts with: gsk_8O69Fsd...
==================================================

 Testing: gemma2-9b-it
 ✅ WORKS! Response: {"diagnosis": "test ok", "recommended_actions": ["action 1"]}

 Testing: llama-3.1-8b-instant
 ✅ WORKS! Response: {"diagnosis": "test ok", "recommended_actions": ["action 1"]}

 Testing: llama3-8b-8192
 ❌ Failed: 400 - Invalid model

==================================================
RESULTS:
✅ Working models: ['gemma2-9b-it', 'llama-3.1-8b-instant']

 Use this in .env:
 GROQ_MODEL=gemma2-9b-it
==================================================
```

## Setup & Configuration

### Prerequisites
- Python 3.8+
- Groq API key (get from https://console.groq.com/keys)
- PostgreSQL database (for storing reasoning output)
- **Personal hotspot or external network (work network will block Groq API)**

### Installation
```bash
cd services/reasoning
pip install -r requirements.txt
```

### Environment Variables (.env)
```
GROQ_API_KEY=<your_groq_api_key>
GROQ_MODEL=llama-3.1-8b-instant
DATABASE_URL=postgresql://user:password@localhost:5432/ai_sre
```

### Run the Service
```bash
uvicorn main:app --port 8003 --reload
```

## Database Schema

The service stores reasoning output in the `reasoning_output` table:

```sql
CREATE TABLE reasoning_output (
  id SERIAL PRIMARY KEY,
  service_name VARCHAR(255),
  severity VARCHAR(10),
  diagnosis TEXT,
  recommended_actions JSONB,
  created_at TIMESTAMP DEFAULT NOW()
);
```

## Error Handling

If the LLM call fails, the service returns a fallback response:
```json
{
  "service_name": "payment-api",
  "severity": "P1",
  "diagnosis": "Unable to analyze - LLM service unavailable",
  "recommended_actions": [
    "Check service logs",
    "Monitor metrics",
    "Contact on-call engineer"
  ],
  "slack_sent": false
}
```

## Troubleshooting

### 400 Bad Request Error
- **First check:** Are you connected to personal hotspot or external network? Work network blocks Groq API.
- Verify your `GROQ_API_KEY` is valid
- Run `test_models.py` to check which models work
- Update `GROQ_MODEL` in `.env` with a working model

### JSON Parsing Errors
- The service automatically extracts JSON from LLM responses
- Handles markdown formatting (```json ... ```)
- Falls back to original string if extraction fails

### Database Connection Issues
- Verify `DATABASE_URL` is correct
- Ensure PostgreSQL is running
- Check database credentials

## Dependencies

| Package | Purpose |
|---------|---------|
| `fastapi` | Web framework |
| `uvicorn` | ASGI server |
| `asyncpg` | PostgreSQL async driver |
| `requests` | HTTP client for Groq API |
| `pydantic` | Data validation |
| `python-dotenv` | Environment variable management |

## Performance Notes

- LLM response time: ~1-3 seconds
- Database insert: ~100ms
- Total endpoint latency: ~2-4 seconds
- Recommended timeout: 30 seconds

## Future Enhancements

- [ ] Caching of similar incident analyses
- [ ] Multi-model comparison for better accuracy
- [ ] Custom prompt templates per service
- [ ] Feedback loop to improve recommendations
- [ ] Async processing for high-volume incidents
