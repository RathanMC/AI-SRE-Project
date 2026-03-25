from pydantic import BaseModel
from typing import List, Dict, Any


class AllowRequest(BaseModel):
    service_name: str
    env: str  # prod | staging | dev


class AllowResponse(BaseModel):
    service_name: str
    allow: bool
    plan: Dict[str, Any]
    basis: Dict[str, Any]
    checked_at: str


class ActionItem(BaseModel):
    type: str  # deploy.rollback | breaker.open | scale.out


class Approvals(BaseModel):
    has_change_ticket: bool = False
    oncall_ack: bool = False


class ValidateRequest(BaseModel):
    service_name: str
    env: str
    action: ActionItem
    approvals: Approvals = Approvals()


class ValidateResponse(BaseModel):
    allow: bool
    reasons: List[str] = []
    basis: Dict[str, Any] = {}
    checked_at: str
