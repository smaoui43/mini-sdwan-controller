"""Path selection with failover and anti-flapping (hysteresis)."""


class PathSelector:
    def __init__(self, links, fail_threshold, recover_threshold):
        self.links = [l["name"] for l in links]
        self.preferred = next(l["name"] for l in links if l.get("preferred"))
        self.fail_threshold = fail_threshold
        self.recover_threshold = recover_threshold
        self.active = self.preferred          # current path (None = no path)
        self.bad = {n: 0 for n in self.links}   # consecutive non-compliant cycles
        self.good = {n: 0 for n in self.links}  # consecutive compliant cycles

    def _update_counters(self, results):
        for name, (passed, _) in results.items():
            if passed:
                self.good[name] += 1
                self.bad[name] = 0
            else:
                self.bad[name] += 1
                self.good[name] = 0

    @staticmethod
    def _score(metrics):
        """Lower is better: latency + jitter + heavy penalty for loss."""
        return metrics["latency_ms"] + metrics["jitter_ms"] + 10 * metrics["loss_pct"]

    def decide(self, metrics, results):
        """Return (new_active_path, reason).

        metrics: {name: measurement dict}
        results: {name: (sla_passed, reasons)}
        """
        self._update_counters(results)
        other = [n for n in self.links if n != self.active]

        # Case: no active path yet (e.g. everything was down) -> pick the best available
        if self.active is None:
            usable = [n for n in self.links if metrics[n]["available"]]
            if not usable:
                return None, "no path available"
            best = min(usable, key=lambda n: self._score(metrics[n]))
            return best, f"{best} is available again"

        active_ok = results[self.active][0]

        # Failover: active link bad for fail_threshold consecutive cycles
        if not active_ok and self.bad[self.active] >= self.fail_threshold:
            candidates = [n for n in other if results[n][0]]
            if candidates:
                best = min(candidates, key=lambda n: self._score(metrics[n]))
                return best, f"{self.active} violates SLA ({'; '.join(results[self.active][1])})"
            # No compliant link: degraded mode, keep any link that still answers
            usable = [n for n in self.links if metrics[n]["available"]]
            if not usable:
                return None, "all links unavailable"
            best = min(usable, key=lambda n: self._score(metrics[n]))
            if best != self.active:
                return best, "no link meets SLA, using the least bad one"
            return self.active, "no link meets SLA, staying on current path"

        # Failback: preferred link compliant for recover_threshold consecutive cycles
        if (self.active != self.preferred
                and self.good[self.preferred] >= self.recover_threshold):
            return self.preferred, f"{self.preferred} stable again"

        return self.active, "no change"
