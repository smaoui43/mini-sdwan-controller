"""SLA evaluation: does a measured link meet the configured thresholds?"""


def check_sla(metrics, sla):
    """Return (passed, reasons). `reasons` lists every violated criterion."""
    if not metrics["available"]:
        return False, ["link unavailable"]

    reasons = []
    if metrics["latency_ms"] > sla["max_latency_ms"]:
        reasons.append(f"latency {metrics['latency_ms']} ms > {sla['max_latency_ms']} ms")
    if metrics["jitter_ms"] > sla["max_jitter_ms"]:
        reasons.append(f"jitter {metrics['jitter_ms']} ms > {sla['max_jitter_ms']} ms")
    if metrics["loss_pct"] > sla["max_loss_pct"]:
        reasons.append(f"loss {metrics['loss_pct']}% > {sla['max_loss_pct']}%")

    return len(reasons) == 0, reasons
