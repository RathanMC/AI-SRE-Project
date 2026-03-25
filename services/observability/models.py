from pydantic import BaseModel

class ObserveRequest(BaseModel):
    service: str
    cpu: float
    error_rate: float
    latency_ms: float

class ObserveResponse(BaseModel):
    incident_id: int
    severity: str
    message: str
