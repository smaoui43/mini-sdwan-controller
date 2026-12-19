#!/usr/bin/env bash
# Applies WAN conditions with tc netem.
# Usage: wan_scenarios.sh <scenario>
#   normal | wan1-degraded | wan2-degraded | both-degraded | wan1-down | wan2-down | clear
# Delay is split in two: half on the client side, half on the router side,
# so the measured RTT equals the value we want to simulate.
set -euo pipefail

if [ "$EUID" -ne 0 ]; then
  echo "Please run with sudo."; exit 1
fi

# set_wan <wan number> <RTT ms> <jitter ms> <loss %>
set_wan() {
  local n="$1" rtt="$2" jitter="$3" loss="$4"
  local half=$((rtt / 2))
  ip netns exec client tc qdisc replace dev "c-wan$n" root netem delay "${half}ms" "${jitter}ms" loss "${loss}%"
  ip netns exec router tc qdisc replace dev "r-wan$n" root netem delay "${half}ms" "${jitter}ms"
  echo "[NETEM] WAN$n : RTT=${rtt}ms jitter=${jitter}ms loss=${loss}%"
}

# clear_wan <wan number> : removes the rules and brings the link back up
clear_wan() {
  local n="$1"
  ip netns exec client tc qdisc del dev "c-wan$n" root 2>/dev/null || true
  ip netns exec router tc qdisc del dev "r-wan$n" root 2>/dev/null || true
  ip netns exec client ip link set "c-wan$n" up
  echo "[NETEM] WAN$n : cleared"
}

# down_wan <wan number> : link becomes unavailable
down_wan() {
  ip netns exec client ip link set "c-wan$1" down
  echo "[NETEM] WAN$1 : DOWN"
}

case "${1:-}" in
  normal)        clear_wan 1; clear_wan 2; set_wan 1 20 2 0;   set_wan 2 40 4 0 ;;
  wan1-degraded) clear_wan 1; clear_wan 2; set_wan 1 200 10 5; set_wan 2 40 4 0 ;;
  wan2-degraded) clear_wan 1; clear_wan 2; set_wan 1 20 2 0;   set_wan 2 180 10 3 ;;
  both-degraded) clear_wan 1; clear_wan 2; set_wan 1 200 10 5; set_wan 2 180 10 3 ;;
  wan1-down)     down_wan 1 ;;
  wan2-down)     down_wan 2 ;;
  clear)         clear_wan 1; clear_wan 2 ;;
  *) echo "Usage: $0 {normal|wan1-degraded|wan2-degraded|both-degraded|wan1-down|wan2-down|clear}"; exit 1 ;;
esac
