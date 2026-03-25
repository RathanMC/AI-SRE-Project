def evaluate_severity(cpu, error_rate, latency_ms):
    if cpu >= 90 or error_rate >= 0.10 or latency_ms >= 3000:
        return "P1"
    elif cpu >= 75 or error_rate >= 0.05 or latency_ms >= 1500:
        return "P2"
    else:
        return "P3"
