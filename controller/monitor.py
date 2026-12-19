
"""Link quality measurement for each WAN, using ping inside the client namespace."""
import re
import statistics
import subprocess

RTT_RE = re.compile(r"time=([\d.]+) ms")


def ping_link(namespace, interface, target, count=5, timeout=1):
    """Ping `target` out of `interface`. Return a dict of measurements.

    -I forces the output interface, so each WAN is measured independently
    of the route currently used by the client.
    """
    cmd = ["ip", "netns", "exec", namespace,
           "ping", "-c", str(count), "-i", "0.2", "-W", str(timeout),
           "-I", interface, target]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True,
                             timeout=count * (timeout + 1) + 5).stdout
    except subprocess.TimeoutExpired:
        out = ""

    rtts = [float(x) for x in RTT_RE.findall(out)]
    received = len(rtts)
    loss = 100.0 * (count - received) / count

    if received == 0:
        return {"available": False, "latency_ms": None,
                "jitter_ms": None, "loss_pct": 100.0}

    # Jitter = mean absolute difference between consecutive RTTs
    diffs = [abs(a - b) for a, b in zip(rtts, rtts[1:])]
    jitter = statistics.mean(diffs) if diffs else 0.0

    return {"available": True,
            "latency_ms": round(statistics.mean(rtts), 1),
            "jitter_ms": round(jitter, 1),
            "loss_pct": round(loss, 1)}


if __name__ == "__main__":
    for name, iface, target in [("WAN1", "c-wan1", "10.0.1.2"),
                                ("WAN2", "c-wan2", "10.0.2.2")]:
        print(name, ping_link("client", iface, target))
