import os
import asyncpg
import httpx
import logging
from datetime import datetime, timedelta
from fastapi import APIRouter
from models import SyncAndAggregateRequest, SyncAndAggregateResponse
from logic import determine_slo_status, compute_aggregate
from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/sync-and-aggregate", response_model=SyncAndAggregateResponse)
async def sync_and_aggregate(req: SyncAndAggregateRequest):
    lookback = req.lookback_seconds or 3600
    after = datetime.utcnow() - timedelta(seconds=lookback)
    
    # Fetch incidents from database (handle NULL created_at)
    conn = await asyncpg.connect(settings.DATABASE_URL)
    incidents = await conn.fetch("""
        SELECT id, service, severity, cpu, error_rate, latency_ms, created_at
        FROM incidents WHERE service = $1 AND (created_at >= $2 OR created_at IS NULL)
        ORDER BY id DESC LIMIT 2000
    """, req.service_name, after)
    
    evals_created = 0
    for inc in incidents:
        slo_status, severity = determine_slo_status(inc["latency_ms"], inc["error_rate"], settings.DEFAULT_LATENCY_SLO_MS, settings.DEFAULT_ERROR_RATE_SLO)
        await conn.execute("""
            INSERT INTO slo_evaluations (service_name, slo_status, severity, created_at)
            VALUES ($1, $2, $3, $4)
        """, inc["service"], slo_status, severity, datetime.utcnow())
        evals_created += 1
    await conn.close()
    
    # Compute aggregate
    incidents_list = [dict(r) for r in incidents]
    aggregate_metrics = compute_aggregate(incidents_list)
    aggregate_payload = {"service_name": req.service_name, "window_seconds": lookback, "metrics": aggregate_metrics, "slo": {"latency_threshold_ms": settings.DEFAULT_LATENCY_SLO_MS, "error_rate_threshold": settings.DEFAULT_ERROR_RATE_SLO}}
    
    # Post to context service
    posted = False
    try:
        async with httpx.AsyncClient() as client:
            await client.post(f"{settings.CONTEXT_SERVICE_URL}/aggregate-input", json=aggregate_payload, timeout=10.0)
        posted = True
    except Exception as e:
        logger.error(f"Context service call failed: {e}")
    
    logger.info(f"SLO evaluation completed: service={req.service_name}, evaluations={evals_created}, posted={posted}")
    return SyncAndAggregateResponse(service_name=req.service_name, evaluations_created=evals_created, aggregate_posted=posted, aggregate_preview=aggregate_payload)

@router.get("/health")
async def health():
    return {"status": "ok", "service": "slo-service"}
