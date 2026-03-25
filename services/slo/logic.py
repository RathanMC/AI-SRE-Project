from typing import List, Tuple, Dict, Any, Optional
import math
from statistics import mean

def determine_slo_status(latency_ms: float, err_rate: float, lat_thr: float, err_thr: float) -> Tuple[str, str]:
    violated = latency_ms > lat_thr or err_rate > err_thr
    if not violated:
        return "ok", "NONE"
    if err_rate > err_thr * 3 or latency_ms > lat_thr * 2:
        return "violation", "SEV-1"
    if err_rate > err_thr * 2 or latency_ms > lat_thr * 1.5:
        return "violation", "SEV-2"
    return "violation", "SEV-3"

def _p95(values: List[float]) -> Optional[float]:
    if not values:
        return None
    s = sorted(values)
    k = 0.95 * (len(s) - 1)
    f = math.floor(k); c = math.ceil(k)
    if f == c:
        return s[int(k)]
    return s[f] * (c - k) + s[c] * (k - f)

def compute_aggregate(incidents: List[Dict]) -> Dict[str, Any]:
    lat_vals = [float(r.get("latency_ms", 0)) for r in incidents if r.get("latency_ms")]
    err_vals = [float(r.get("error_rate", 0)) for r in incidents if r.get("error_rate")]
    cpu_vals = [float(r.get("cpu", 0)) for r in incidents if r.get("cpu")]
    
    return {
        "latency": {"count": len(lat_vals), "p95": _p95(lat_vals), "avg": mean(lat_vals) if lat_vals else None, "latest": lat_vals[0] if lat_vals else None},
        "error_rate": {"count": len(err_vals), "p95": _p95(err_vals), "avg": mean(err_vals) if err_vals else None, "latest": err_vals[0] if err_vals else None},
        "cpu": {"count": len(cpu_vals), "p95": _p95(cpu_vals), "avg": mean(cpu_vals) if cpu_vals else None, "latest": cpu_vals[0] if cpu_vals else None},
    }
