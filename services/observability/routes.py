import os
import asyncpg
import httpx
import logging
from dotenv import load_dotenv
from fastapi import APIRouter
from models import ObserveRequest, ObserveResponse
from slo_evaluator import evaluate_severity

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
load_dotenv()
router = APIRouter()
@router.post("/observe", response_model=ObserveResponse)
async def observe(req: ObserveRequest):
   # Step 1 - check severity
   severity = evaluate_severity(req.cpu, req.error_rate, req.latency_ms)
   # Step 2 - save to database
   conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
   incident_id = await conn.fetchval("""
       INSERT INTO incidents (service, severity, status, cpu, error_rate, latency_ms)
       VALUES ($1, $2, 'OPEN', $3, $4, $5)
       RETURNING id
   """, req.service, severity, req.cpu, req.error_rate, req.latency_ms)
   await conn.close()
   logger.info(f"Incident created: id={incident_id}, service={req.service}, severity={severity}, status=OPEN, cpu={req.cpu}, error_rate={req.error_rate}, latency_ms={req.latency_ms}")
   # Step 3 - call context service
   try:
       async with httpx.AsyncClient() as client:
           await client.post(
               os.getenv("CONTEXT_SERVICE_URL") + "/aggregate",
               json={"incident_id": incident_id},
               timeout=5.0
           )
   except Exception as e:
       logger.error(f"Context service call failed: {e}")
   # Step 4 - return response
   return ObserveResponse(
       incident_id=incident_id,
       severity=severity,
       message=f"Incident #{incident_id} created for {req.service}"
   )
@router.get("/health")
async def health():
   return {"status": "ok"}