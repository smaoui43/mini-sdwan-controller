# Test scenarios

SLA: latency <= 100 ms, jitter <= 30 ms, loss <= 2 %.
Anti-flapping: failover after 3 consecutive bad cycles, failback after 5 consecutive good cycles.

| # | Scenario | Expected | Observed | Screenshot |
|---|---|---|---|---|
| 1 | WAN1 and WAN2 normal | Active path stays WAN1 | WAN1 ~21 ms, WAN2 ~42 ms, no decision | 04 |
| 2 | WAN1 degraded (200 ms, 5 % loss) | Failover to WAN2 after 3 cycles | `[FAILOVER] Switching to WAN2` | 07 |
| 3 | WAN2 degraded while WAN2 is active | Switch to WAN1 | `active_path: WAN1`, WAN2 `FAILED` (187 ms) | 13 |
| 4 | WAN1 down | Failover to WAN2, no crash | `[WARN]` then `[FAILOVER]` to WAN2 | 09 |
| 5 | Both links down | No path available | `[ALERT] No path available`, `Active path: None` | 10 |
| 6 | Links restored | Controller recovers a path | `[DECISION] WAN1 is available again` | 11 |
| 7 | Short degradation spike | No path change | No `[FAILOVER]` observed during brief spikes (spike cycle not captured) | n/a |
| - | WAN1 stable again after failover | Failback to WAN1 after 5 cycles | `[FAILBACK] Switching to WAN1` | 08 |

## Notes

- A down interface loses its routes, so the controller rewrites the route every cycle.
- With few pings per cycle, loss is noisy (0 % observed at 3 % configured). Latency drives most decisions.
- Known limitation: a hard link failure takes about 3 cycles to trigger failover.
