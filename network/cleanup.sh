#!/usr/bin/env bash
# Removes the whole lab. Deleting a namespace also deletes the veth inside it.
for ns in client router server; do
  ip netns del "$ns" 2>/dev/null || true
done
echo "[OK] Lab removed."
