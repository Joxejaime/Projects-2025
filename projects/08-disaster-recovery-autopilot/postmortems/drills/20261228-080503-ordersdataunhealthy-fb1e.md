# Postmortem: Orders data is missing or unreachable

> **Status: DRAFT, generated automatically** by drpilot on 2026-12-28T08:05:33.495Z. Facts below come from
> the alert, the responder's timeline and the recovery steps. Sections marked TODO need a human, and
> the draft is not finished until they are filled in and the document is reviewed.

| | |
|---|---|
| Incident | `20261228-080503-ordersdataunhealthy-fb1e` |
| Service | orders |
| Severity | page |
| Alert | `OrdersDataUnhealthy` |
| Impact | 2026-12-28T08:04:58.488Z to 2026-12-28T08:05:28.488Z (30.0s) |
| Automated recovery | succeeded (verified) |

## Summary

`OrdersDataUnhealthy` fired for **orders** at 2026-12-28T08:05:03.495Z. Outcome: service was recovered automatically by playbook `orders-restore-from-snapshot`. Impact lasted 30.0s.

Alert description: The orders service reports its tables missing or its database unavailable for 1 minute.

**TODO (human):** one or two sentences a non-engineer could follow: who was affected and how.

## Key times

| Measure | Value |
|---|---|
| Time to detect (impact start to alert) | 5.0s |
| Time to mitigate (alert to verified recovery) | 1.6s |
| Time to recover (impact start to service restored) | 6.6s |
| Total impact (impact start to alert resolved) | 30.0s |

Automated recovery counts only once consecutive health probes pass, so it can finish slightly after the alert resolved.

## Recovery objectives

| Objective | Target | Observed | Result |
|---|---|---|---|
| RTO (impact start to service restored) | 5m 00s | 6.6s | **met** |
| RPO (last good snapshot to impact start) | 15m 00s | 1m 37s | **met** |

## Facts reported by recovery steps

| Fact | Value |
|---|---|
| `restore_seconds` | 0.04 |
| `rows_order_items` | 5 |
| `rows_orders` | 5 |
| `snapshot` | orders-20261228T080321Z |
| `snapshot_age_seconds` | 102.8 |
| `snapshot_created_at` | 2026-12-28T08:03:21Z |
| `snapshots_skipped` | 0 |

## Timeline (UTC)

| Time | Kind | Event |
|---|---|---|
| 2026-12-28T08:04:58.488Z | impact | Impact began (alert condition first true) |
| 2026-12-28T08:05:03.495Z | alert | OrdersDataUnhealthy fired (page); incident opened |
| 2026-12-28T08:05:03.495Z | automation | Playbook 'orders-restore-from-snapshot' selected (up to 2 attempt(s)) |
| 2026-12-28T08:05:03.496Z | automation | Recovery attempt 1 started |
| 2026-12-28T08:05:03.809Z | step | Restore newest verified snapshot: ok (exit 0) |
| 2026-12-28T08:05:05.050Z | verify | Health probes: passed (3 consecutive healthy probes (3 total)) |
| 2026-12-28T08:05:05.050Z | verify | Validate recovered data and write path: passed (exit 0) |
| 2026-12-28T08:05:05.050Z | verify | Verification passed |
| 2026-12-28T08:05:05.050Z | mitigated | Service recovered by automation (attempt 1) |
| 2026-12-28T08:05:28.488Z | resolved | OrdersDataUnhealthy resolved; impact over |
| 2026-12-28T08:05:33.495Z | postmortem | Postmortem draft generated |

## Automated recovery

### Attempt 1: verified recovery

| Step | Result | Took | Detail |
|---|---|---|---|
| Restore newest verified snapshot | ok | 0.31s | exit 0 |
| Health probes | ok | 1.02s | 3 consecutive healthy probes (3 total) |
| Validate recovered data and write path | ok | 0.22s | exit 0 |

<details><summary>Step output</summary>

**Restore newest verified snapshot**

```
PASS  connect: database reachable
PASS  schema: tables present: orders, order_items
PASS  row counts: match manifest: orders=5, order_items=5
PASS  orphans: no order item without an order
PASS  totals: every order total equals the sum of its items
restored orders-20261228T080321Z (2026-12-28T08:03:21Z)
{"facts": {"snapshot": "orders-20261228T080321Z", "snapshot_created_at": "2026-12-28T08:03:21Z", "snapshot_age_seconds": 102.8, "restore_seconds": 0.04, "snapshots_skipped": 0, "rows_orders": 5, "rows_order_items": 5}}
```

**Validate recovered data and write path**

```
PASS  connect: database reachable
PASS  schema: tables present: orders, order_items
PASS  row counts: orders=5, order_items=5 (no manifest to compare)
PASS  orphans: no order item without an order
PASS  totals: every order total equals the sum of its items
PASS  write path: order 6 written through the service, found in the database, removed
{"facts": {"rows_orders": 5, "rows_order_items": 5}}
```

</details>

## Alert details

| Label | Value |
|---|---|
| `alertname` | OrdersDataUnhealthy |
| `autoremediate` | true |
| `environment` | local |
| `instance` | orders:8090 |
| `job` | orders |
| `service` | orders |
| `severity` | page |

Runbook: docs/runbooks/orders-data-unhealthy.md

## Root cause and contributing factors

**TODO (human):** the automation knows the symptom and what restored service, not why it broke. Describe systems
and decisions, not people, and keep asking why until you reach something that can be fixed.

## What went well / what went poorly / where we got lucky

- Went well: automation restored service 1.6s after the alert, verified by health probes.
- **TODO (human):** add what the timeline cannot show.

## Action items

| Action | Type | Owner | Due |
|---|---|---|---|
| Find and fix what caused the failure in the first place | prevent | TODO | TODO |
