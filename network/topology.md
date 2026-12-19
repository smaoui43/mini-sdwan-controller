# Network topology

```
            WAN1 10.0.1.0/24
  client ==================== router ---- server
   |  (c-wan1 .1 / r-wan1 .2)    |   10.0.3.0/24
   |                             |   (r-srv .1 / s-eth .2)
   +====================== WAN2 10.0.2.0/24
        (c-wan2 .1 / r-wan2 .2)
```

| Namespace | Interface | IP | Role |
|---|---|---|---|
| client | c-wan1 | 10.0.1.1/24 | Output to WAN1 |
| client | c-wan2 | 10.0.2.1/24 | Output to WAN2 |
| router | r-wan1 | 10.0.1.2/24 | WAN1 ingress |
| router | r-wan2 | 10.0.2.2/24 | WAN2 ingress |
| router | r-srv | 10.0.3.1/24 | Link to the server |
| server | s-eth | 10.0.3.2/24 | Server interface |

## Routing

- `router`: `net.ipv4.ip_forward=1`.
- `client`: `10.0.3.0/24 via 10.0.1.2 dev c-wan1` (WAN1) or `via 10.0.2.2 dev c-wan2` (WAN2). The controller rewrites this route (`ip route replace`) on every cycle.
- `server`: default route via `10.0.3.1`.

## Measurement

Each WAN is measured independently with `ping -I <interface> <router IP on that link>`, regardless of the active path.

## WAN impairment

`tc netem` on `c-wanN` (client) and `r-wanN` (router). The RTT is split in two, half on each side.
