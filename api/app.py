"""REST API: read controller state, start/stop monitoring, apply lab scenarios."""
import subprocess
import threading
import time
from functools import wraps

from flask import Flask, jsonify, request

from controller.main import load_config, run_cycle
from controller.path_selector import PathSelector

cfg = load_config()
by_name = {l["name"]: l for l in cfg["links"]}
mon = cfg["monitoring"]
selector = PathSelector(cfg["links"], mon["fail_threshold"], mon["recover_threshold"])

state = {"running": False, "metrics": {}, "results": {}}
lock = threading.Lock()
stop_event = threading.Event()
thread = None

# Whitelist: only these scenarios can be applied through the API
DEGRADE = {"1": "wan1-degraded", "2": "wan2-degraded"}

app = Flask(__name__)


def require_token(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if request.headers.get("X-API-Token") != cfg["api"]["token"]:
            return jsonify({"error": "unauthorized"}), 401
        return f(*a, **kw)
    return wrapper


def monitor_loop():
    while not stop_event.is_set():
        metrics, results, _ = run_cycle(cfg, selector, by_name)
        with lock:
            state["metrics"], state["results"] = metrics, results
        stop_event.wait(mon["interval_s"])


def wan_view(name):
    m = state["metrics"].get(name)
    if not m:
        return None
    passed = state["results"][name][0]
    return {"latency_ms": m["latency_ms"], "jitter_ms": m["jitter_ms"],
            "packet_loss": m["loss_pct"], "available": m["available"],
            "sla_status": "PASSED" if passed else "FAILED"}


@app.get("/")
def index():
    return jsonify({"service": "Mini SD-WAN Controller", "monitoring": state["running"],
                    "active_path": selector.active})


@app.get("/status")
def status():
    return jsonify({"active_path": selector.active, "preferred": selector.preferred,
                    "monitoring": state["running"]})


@app.get("/metrics")
def metrics():
    with lock:
        out = {"active_path": selector.active}
        for name in by_name:
            out[name.lower()] = wan_view(name)
    return jsonify(out)


@app.post("/monitor/start")
@require_token
def start():
    global thread
    if state["running"]:
        return jsonify({"status": "already running"})
    stop_event.clear()
    thread = threading.Thread(target=monitor_loop, daemon=True)
    thread.start()
    state["running"] = True
    return jsonify({"status": "started"})


@app.post("/monitor/stop")
@require_token
def stop():
    stop_event.set()
    state["running"] = False
    return jsonify({"status": "stopped"})


@app.post("/wan/<n>/degrade")
@require_token
def degrade(n):
    if n not in DEGRADE:
        return jsonify({"error": "unknown WAN"}), 404
    r = subprocess.run(["network/wan_scenarios.sh", DEGRADE[n]], capture_output=True, text=True)
    return jsonify({"applied": DEGRADE[n], "ok": r.returncode == 0})


@app.post("/wan/<n>/restore")
@require_token
def restore(n):
    r = subprocess.run(["network/wan_scenarios.sh", "normal"], capture_output=True, text=True)
    return jsonify({"applied": "normal", "ok": r.returncode == 0})


if __name__ == "__main__":
    app.run(host=cfg["api"]["host"], port=cfg["api"]["port"], threaded=True)
