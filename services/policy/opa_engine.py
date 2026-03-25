import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional
import httpx


class OPAHttpEngine:
    def __init__(self):
        self.base = os.getenv("OPA_URL", "http://127.0.0.1:8181/v1/data/reco").rstrip("/")
        self.health_url = os.getenv("OPA_HEALTH_URL", "http://127.0.0.1:8181/health")
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=10.0, trust_env=False)
        return self._client

    async def post(self, entrypoint: str, body: dict) -> Any:
        client = await self._get_client()
        r = await client.post(f"{self.base}/{entrypoint}", json=body)
        r.raise_for_status()
        return (r.json() or {}).get("result")

    async def metadata(self) -> Dict[str, Any]:
        try:
            client = await self._get_client()
            r = await client.get(self.health_url)
            ok = r.status_code == 200
            try:
                detail = r.json()
            except Exception:
                detail = r.text
        except Exception as e:
            ok, detail = False, {"error": str(e)}
        return {
            "opa_url": self.base,
            "health_url": self.health_url,
            "health_ok": ok,
            "detail": detail,
            "checked_at": datetime.now(timezone.utc).isoformat()
        }


opa_engine = OPAHttpEngine()
