"""Main loop: measure -> check SLA -> decide -> update the client route."""
import subprocess
import time

import yaml

from controller.monitor import ping_link
from controller.path_selector import PathSelector
from controller.sla import check_sla


def load_config(path="config/settings.yaml"):
    with open(path) as f:
        return yaml.safe_load(f)


def set_route(cfg, link):
    """Point the client route to `link`. replace = idempotent (add or update).

    Never crashes: if the link is down the kernel refuses the route, we only warn.
    """
    r = subprocess.run(["ip", "netns", "exec", cfg["namespace"], "ip", "route", "replace",
                        cfg["destination"], "via", link["gateway"], "dev", link["interface"]],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"[WARN] Cannot set route via {link['name']}: {r.stderr.strip()}")
        return False
    return True


def remove_route(cfg):
    subprocess.run(["ip", "netns", "exec", cfg["namespace"], "ip", "route", "del",
                    cfg["destination"]], capture_output=True)


def run_cycle(cfg, selector, by_name):
    """One monitoring cycle. Returns (metrics, results, active_path)."""
    mon = cfg["monitoring"]
    metrics, results = {}, {}
    for link in cfg["links"]:
        m = ping_link(cfg["namespace"], link["interface"], link["target"],
                      count=mon["ping_count"])
        metrics[link["name"]] = m
        results[link["name"]] = check_sla(m, cfg["sla"])
        if m["available"]:
            print(f"[INFO] {link['name']} : latency={m['latency_ms']} ms, "
                  f"jitter={m['jitter_ms']} ms, loss={m['loss_pct']}%")
        else:
            print(f"[INFO] {link['name']} : DOWN")

    previous = selector.active
    new, reason = selector.decide(metrics, results)

    if new != previous:
        if new is None:
            remove_route(cfg)
            print(f"[DECISION] {reason}")
            print("[ALERT] No path available.")
        else:
            print(f"[DECISION] {reason}")
            kind = "FAILBACK" if new == selector.preferred else "FAILOVER"
            print(f"[{kind}] Switching to {new}.")
        selector.active = new

    # Idempotent: rewrite the route every cycle (an interface that went down loses its routes)
    if selector.active is not None:
        set_route(cfg, by_name[selector.active])
    return metrics, results, selector.active


def main():
    cfg = load_config()
    mon = cfg["monitoring"]
    by_name = {l["name"]: l for l in cfg["links"]}
    selector = PathSelector(cfg["links"], mon["fail_threshold"], mon["recover_threshold"])
    print(f"[START] Controller started. Preferred path: {selector.preferred}")
    try:
        while True:
            _, _, active = run_cycle(cfg, selector, by_name)
            print(f"[STATUS] Active path: {active}\n")
            time.sleep(mon["interval_s"])
    except KeyboardInterrupt:
        print("\n[STOP] Controller stopped.")


if __name__ == "__main__":
    main()
