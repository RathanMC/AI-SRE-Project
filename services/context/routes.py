import os
import asyncpg
import httpx
from fastapi import APIRouter
from models import AggregateRequest, AggregateResponse

router = APIRouter()

@router.post("/aggregate", response_model=AggregateResponse)
async def aggregate(req: AggregateRequest):
    # Step 1 - Connect to database
    conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
    
    # Step 2 - Fetch latest incident
    latest_incident = await conn.fetchrow("""
        SELECT id, service, severity, cpu, error_rate, latency_ms, created_at
        FROM incidents WHERE service = $1 ORDER BY created_at DESC NULLS LAST LIMIT 1
    """, req.service_name)
    
    # Step 3 - Count total incidents
    total_incidents = await conn.fetchval("SELECT COUNT(*) FROM incidents WHERE service = $1", req.service_name)
    
    # Step 4 - Fetch latest SLO evaluation
    latest_slo = await conn.fetchrow("""
        SELECT slo_status, severity FROM slo_evaluations
        WHERE service_name = $1 ORDER BY created_at DESC LIMIT 1
    """, req.service_name)
    
    # Step 5 - Count SLO violations
    slo_violations = await conn.fetchval("""
        SELECT COUNT(*) FROM slo_evaluations WHERE service_name = $1 AND slo_status = 'violation'
    """, req.service_name)
    
    # Step 6 - Close connection
    await conn.close()
    
    # Step 7 - Build summary
    latest_sev = latest_incident["severity"] if latest_incident else "N/A"
    latest_cpu = latest_incident["cpu"] if latest_incident else None
    latest_err = latest_incident["error_rate"] if latest_incident else None
    latest_lat = latest_incident["latency_ms"] if latest_incident else None
    slo_status = latest_slo["slo_status"] if latest_slo else "unknown"
    slo_severity = latest_slo["severity"] if latest_slo else "NONE"
    
    summary = f"Service {req.service_name} has {total_incidents} incidents. Latest severity {latest_sev}. CPU: {latest_cpu}%, Error Rate: {latest_err}, Latency: {latest_lat}ms. SLO violations: {slo_violations} ({slo_severity})."
    
    context_payload = {"service_name": req.service_name, "total_incidents": total_incidents, "latest_severity": latest_sev, "latest_cpu": latest_cpu, "latest_error_rate": latest_err, "latest_latency_ms": latest_lat, "slo_violations": slo_violations, "slo_status": slo_status, "slo_severity": slo_severity, "summary": summary}
    
    # Step 8 - Send to reasoning service
    sent = False
    try:
        async with httpx.AsyncClient() as client:
            await client.post(os.getenv("REASONING_SERVICE_URL") + "/reason", json=context_payload, timeout=5.0)
        sent = True
    except Exception as e:
        print(f"Warning: Reasoning service not reachable - {e}")
    
    # Step 9 - Return response
    return AggregateResponse(service_name=req.service_name, total_incidents=total_incidents, latest_severity=latest_sev, latest_cpu=latest_cpu, latest_error_rate=latest_err, latest_latency_ms=latest_lat, slo_violations=slo_violations, slo_status=slo_status, slo_severity=slo_severity, summary=summary, context_sent_to_reasoning=sent)

@router.get("/health")
async def health():
    return {"status": "ok"}
