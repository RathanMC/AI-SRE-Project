from pydantic import BaseModel
from typing import Optional, Dict, Any

class SyncAndAggregateRequest(BaseModel):
    service_name: str
    lookback_seconds: Optional[int] = 3600

class SyncAndAggregateResponse(BaseModel):
    service_name: str
    evaluations_created: int
    aggregate_posted: bool
    aggregate_preview: Dict[str, Any]
