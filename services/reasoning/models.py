from pydantic import BaseModel
from typing import List

class ReasonRequest(BaseModel):
    service_name: str
    total_incidents: int
    latest_severity: str
    latest_cpu: float
    latest_error_rate: float
    latest_latency_ms: float
    slo_violations: int
    slo_status: str
    slo_severity: str
    summary: str

class ReasonResponse(BaseModel):
    service_name: str
    severity: str
    diagnosis: str
    recommended_actions: List[str]
    slack_sent: bool
