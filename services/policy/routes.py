import os
import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from dotenv import load_dotenv

from models import AllowRequest, AllowResponse, ValidateRequest, ValidateResponse
from opa_engine import opa_engine

load_dotenv()
router = APIRouter(prefix="/policy", tags=["Policy"])

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:root@localhost:5432/AI_SRE")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def fetch_latest_reasoning(service_name: str) -> Optional[Dict[str, Any]]:
    try:
        db = SessionLocal()
        row = db.execute(
            text("""
                SELECT id, service_name, severity, diagnosis, recommended_actions, created_at
                FROM reasoning_output
                WHERE service_name = :svc
                ORDER BY created_at DESC
                LIMIT 1
            """),
            {"svc": service_name}
        ).mappings().first()
        db.close()
        return dict(row) if row else None
    except Exception as e:
        print(f"[policy] DB error: {e}")
        return None


def parse_actions(row: dict) -> list:
    actions = row.get("recommended_actions") or []
    if isinstance(actions, str):
        try:
            actions = json.loads(actions)
        except Exception:
            actions = []
    return actions


def build_basis(row: dict, actions: list) -> dict:
    return {
        "reasoning_id": row["id"],
        "service_name": row["service_name"],
        "severity": row.get("severity"),
        "diagnosis": row.get("diagnosis"),
        "recommended_actions": actions,
        "created_at": row["created_at"].isoformat() if row.get("created_at") else None
    }


def build_input_doc(row: dict, env: str, actions: list) -> dict:
    return {
        "env": env,
        "service_name": row["service_name"],
        "reasoning": {
            "severity": row.get("severity") or "",
            "diagnosis": row.get("diagnosis") or "",
            "recommended_actions": actions
        }
    }


@router.get("/health")
async def health():
    return {"status": "ok", "service": "policy-service"}


@router.get("/health-opa")
async def health_opa():
    return await opa_engine.metadata()


@router.post("/allow", response_model=AllowResponse)
async def allow(req: AllowRequest):
    row = fetch_latest_reasoning(req.service_name)
    if not row:
        raise HTTPException(status_code=404, detail=f"No reasoning_output for service='{req.service_name}'")

    actions = parse_actions(row)
    input_doc = build_input_doc(row, req.env, actions)

    try:
        allow_res = await opa_engine.post("allow", {"input": input_doc})
        plan_res = await opa_engine.post("plan", {"input": input_doc})
    except Exception as e:
        print(f"[policy] OPA error: {e}")
        allow_res = False
        plan_res = {"guardrails": []}

    return AllowResponse(
        service_name=req.service_name,
        allow=bool(allow_res),
        plan=plan_res or {"guardrails": []},
        basis=build_basis(row, actions),
        checked_at=datetime.now(timezone.utc).isoformat()
    )


@router.post("/validate-action", response_model=ValidateResponse)
async def validate_action(req: ValidateRequest):
    row = fetch_latest_reasoning(req.service_name)
    if not row:
        raise HTTPException(status_code=404, detail=f"No reasoning_output for service='{req.service_name}'")

    actions = parse_actions(row)
    input_doc = build_input_doc(row, req.env, actions)
    input_doc["action"] = {"type": req.action.type}
    input_doc["approvals"] = req.approvals.model_dump()

    try:
        val = await opa_engine.post("validate_action", {"input": input_doc}) or {}
    except Exception as e:
        print(f"[policy] OPA error: {e}")
        val = {}

    return ValidateResponse(
        allow=bool(val.get("allow", False)),
        reasons=val.get("reasons") or [],
        basis=build_basis(row, actions),
        checked_at=datetime.now(timezone.utc).isoformat()
    )


@router.get("/reasoning/recent")
def recent_reasoning(service_name: str = Query(...), limit: int = Query(10, gt=0, le=100)):
    try:
        db = SessionLocal()
        rows = db.execute(
            text("""
                SELECT id, service_name, severity, diagnosis, recommended_actions, created_at
                FROM reasoning_output
                WHERE service_name = :svc
                ORDER BY created_at DESC
                LIMIT :lim
            """),
            {"svc": service_name, "lim": limit}
        ).mappings().all()
        db.close()
    except Exception as e:
        print(f"[policy] DB error: {e}")
        return []

    result = []
    for r in rows:
        row_dict = dict(r)
        row_dict["recommended_actions"] = parse_actions(row_dict)
        result.append(row_dict)
    return result
