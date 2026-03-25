from pydantic import BaseModel
from typing import Optional

class AggregateRequest(BaseModel):
    service_name: str
    lookback_seconds: Optional[int] = 3600

class AggregateResponse(BaseModel):
    service_name: str
    total_incidents: int
    latest_severity: Optional[str]
    latest_cpu: Optional[float]
    latest_error_rate: Optional[float]
    latest_latency_ms: Optional[float]
    slo_violations: int
    slo_status: Optional[str]
    slo_severity: Optional[str]
    summary: str
    context_sent_to_reasoning: bool
