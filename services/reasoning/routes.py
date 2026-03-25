import os
import asyncpg
import json
from dotenv import load_dotenv
from fastapi import APIRouter
from models import ReasonRequest, ReasonResponse
from llm_client import call_groq


load_dotenv()
router = APIRouter()

@router.post("/reason", response_model=ReasonResponse)
async def reason(req: ReasonRequest):
    # Step 1 - Call Groq LLM with the summary
    try:
        llm_result = call_groq(
            summary=req.summary,
            service_name=req.service_name,
            severity=req.latest_severity
        )
    except Exception as e:
        print(f"LLM call failed: {e}")
        llm_result = {
            "diagnosis": "Unable to analyze - LLM service unavailable",
            "recommended_actions": ["Check service logs", "Monitor metrics", "Contact on-call engineer"]
        }
    
    # Step 2 - Store reasoning output in DB
    conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
    await conn.execute("""
        INSERT INTO reasoning_output
        (service_name, severity, diagnosis, recommended_actions, created_at)
        VALUES ($1, $2, $3, $4, NOW())
    """, req.service_name, req.latest_severity,
        llm_result.get("diagnosis", ""),
        json.dumps(llm_result.get("recommended_actions", [])))
    await conn.close()
    
    # Step 3 - Send Slack alert
    slack_sent = False
    
    # Step 4 - Return response
    return ReasonResponse(
        service_name=req.service_name,
        severity=req.latest_severity,
        diagnosis=llm_result.get("diagnosis", ""),
        recommended_actions=llm_result.get("recommended_actions", []),
        slack_sent=slack_sent
    )

@router.get("/health")
async def health():
    return {"status": "ok"}
