#!/usr/bin/env bash
# Builds the lab: client --(WAN1/WAN2)--> router --> server
set -euo pipefail

if [ "$EUID" -ne 0 ]; then
  echo "Please run with sudo."; exit 1
fi

DIR="$(cd "$(dirname "$0")" && pwd)"
"$DIR/cleanup.sh"

# 1. Namespaces
for ns in client router server; do
  ip netns add "$ns"
  ip netns exec "$ns" ip link set lo up
done

# 2. veth pairs
ip link add dev c-wan1 type veth peer name r-wan1
ip link add dev c-wan2 type veth peer name r-wan2
ip link add dev r-srv  type veth peer name s-eth

# 3. Move each end into its namespace
ip link set c-wan1 netns client
ip link set c-wan2 netns client
ip link set r-wan1 netns router
ip link set r-wan2 netns router
ip link set r-srv  netns router
ip link set s-eth  netns server

# 4. IP addresses
ip netns exec client ip addr add 10.0.1.1/24 dev c-wan1
ip netns exec client ip addr add 10.0.2.1/24 dev c-wan2
ip netns exec router ip addr add 10.0.1.2/24 dev r-wan1
ip netns exec router ip addr add 10.0.2.2/24 dev r-wan2
ip netns exec router ip addr add 10.0.3.1/24 dev r-srv
ip netns exec server ip addr add 10.0.3.2/24 dev s-eth

# 5. Bring interfaces up
ip netns exec client ip link set c-wan1 up
ip netns exec client ip link set c-wan2 up
ip netns exec router ip link set r-wan1 up
ip netns exec router ip link set r-wan2 up
ip netns exec router ip link set r-srv  up
ip netns exec server ip link set s-eth  up

# 6. Routing
ip netns exec router sysctl -qw net.ipv4.ip_forward=1
ip netns exec client ip route replace 10.0.3.0/24 via 10.0.1.2 dev c-wan1
ip netns exec server ip route replace default via 10.0.3.1

echo "[OK] Lab ready. Active path: WAN1."
