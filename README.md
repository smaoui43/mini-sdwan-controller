# Mini SD-WAN Controller & Network Automation Lab

A lightweight SD-WAN controller prototype built on Linux network namespaces. It monitors two simulated WAN links, enforces SLA thresholds, fails over automatically with anti-flapping protection, and exposes everything through a REST API. Configuration is generated with Ansible and Jinja2.

> Educational simulation inspired by SD-WAN principles. Not a production SD-WAN solution.

## Architecture

```
            WAN1 10.0.1.0/24
  client ==================== router ---- server
   |                             |   10.0.3.0/24
   +====================== WAN2 10.0.2.0/24
```

| Namespace | Interface | IP | Role |
|---|---|---|---|
| client | c-wan1 / c-wan2 | 10.0.1.1 / 10.0.2.1 | Traffic source, path chosen here |
| router | r-wan1 / r-wan2 / r-srv | 10.0.1.2 / 10.0.2.2 / 10.0.3.1 | Forwards traffic (`ip_forward=1`) |
| server | s-eth | 10.0.3.2 | Destination |

Full details: [network/topology.md](network/topology.md)

## Features

- Two independent WAN paths built with network namespaces and veth pairs
- WAN impairment (latency, jitter, loss, link down) with `tc netem`
- Per-link measurement with `ping -I`: latency, jitter, packet loss, availability
- Configurable SLA thresholds in `config/settings.yaml`
- Best-path selection with automatic failover and failback
- Anti-flapping: 3 consecutive bad cycles before failover, 5 good cycles before failback
- REST API (Flask) with token-protected actions, listening on localhost only
- Ansible playbook and Jinja2 template generating the controller configuration

## How it works

Each cycle the controller measures both links, checks them against the SLA, then decides:

1. One compliant link: use it.
2. No compliant link: use the least bad one that still answers, or none if both are down.
3. Active link bad for 3 consecutive cycles: fail over to the best compliant link.
4. Preferred link (WAN1) compliant for 5 consecutive cycles: fail back.

The route is rewritten every cycle with `ip route replace`, because a link that goes down loses its routes.

## Requirements

Ubuntu (tested on 26.04), root privileges, `iproute2`, Python 3, `python3-venv`.

## Installation

```bash
git clone https://github.com/smaoui43/mini-sdwan-controller.git
cd mini-sdwan-controller
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
sudo network/setup.sh
```

## Usage

```bash
# Run the controller
sudo .venv/bin/python -m controller.main

# In another terminal, simulate conditions
sudo network/wan_scenarios.sh wan1-degraded
sudo network/wan_scenarios.sh wan1-down
sudo network/wan_scenarios.sh normal

# Remove the lab
sudo network/cleanup.sh
```

Available scenarios: `normal`, `wan1-degraded`, `wan2-degraded`, `both-degraded`, `wan1-down`, `wan2-down`, `clear`.

## REST API

```bash
sudo .venv/bin/python -m api.app
```

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/` | no | Controller state |
| GET | `/status` | no | Active path |
| GET | `/metrics` | no | Metrics and SLA status per link |
| POST | `/monitor/start` | token | Start monitoring |
| POST | `/monitor/stop` | token | Stop monitoring |
| POST | `/wan/1/degrade` and `/wan/2/degrade` | token | Apply a predefined degradation |
| POST | `/wan/1/restore` and `/wan/2/restore` | token | Restore normal conditions |

Protected endpoints require the `X-API-Token` header (set in `config/settings.yaml`). Change the default token before any use beyond the lab.

```bash
curl -s http://127.0.0.1:5000/metrics | jq
curl -s -X POST -H "X-API-Token: change-me-lab-only" http://127.0.0.1:5000/wan/1/degrade
```

## Ansible

```bash
pip install ansible-core
ansible-playbook -i ansible/inventory.ini ansible/playbook.yml --ask-become-pass
```

The playbook renders `config/settings.generated.yaml` from `ansible/templates/settings.yaml.j2` and `ansible/group_vars/all.yml`, then rebuilds the lab.

## Tests and screenshots

Seven scenarios are documented in [tests/test_scenarios.md](tests/test_scenarios.md).

| Failover (WAN1 degraded) | Failback |
|---|---|
| ![failover](screenshots/07-failover.png) | ![failback](screenshots/08-failback.png) |

| No path available | API metrics |
|---|---|
| ![no path](screenshots/10-scenario5-no-path.png) | ![api](screenshots/12-api-metrics.png) |

All screenshots are in [screenshots/](screenshots/).

## Known limitations

- A hard link failure takes about 3 cycles (around 12 s) to trigger failover, the price of anti-flapping.
- Loss is noisy with 5 pings per cycle; latency drives most decisions.
- Flask development server, localhost only, static token: lab use only.

## Project structure

```
network/      setup.sh, cleanup.sh, wan_scenarios.sh, topology.md
controller/   monitor.py, sla.py, path_selector.py, main.py
api/          app.py
config/       settings.yaml, settings.generated.yaml
ansible/      inventory.ini, playbook.yml, group_vars/, templates/
tests/        test_scenarios.md
screenshots/  demo captures
```
