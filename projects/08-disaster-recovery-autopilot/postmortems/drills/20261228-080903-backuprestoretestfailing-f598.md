# Postmortem: The newest database snapshot does not restore, or backups have stopped

> **Status: DRAFT, generated automatically** by drpilot on 2026-12-28T08:09:33.495Z. Facts below come from
> the alert, the responder's timeline and the recovery steps. Sections marked TODO need a human, and
> the draft is not finished until they are filled in and the document is reviewed.

| | |
|---|---|
| Incident | `20261228-080903-backuprestoretestfailing-f598` |
| Service | backups |
| Severity | ticket |
| Alert | `BackupRestoreTestFailing` |
| Impact | 2026-12-28T08:08:58.488Z to 2026-12-28T08:09:28.488Z (30.0s) |
| Automated recovery | succeeded (verified) |

## Summary

`BackupRestoreTestFailing` fired for **backups** at 2026-12-28T08:09:03.493Z. Outcome: service was recovered automatically by playbook `backup-refresh`. Impact lasted 30.0s.

Alert description: The scheduled restore test failed. A backup that has not been restored is a hope, not a backup.

**TODO (human):** one or two sentences a non-engineer could follow: who was affected and how.

## Key times

| Measure | Value |
|---|---|
| Time to detect (impact start to alert) | 5.0s |
| Time to mitigate (alert to verified recovery) | 0.6s |
| Time to recover (impact start to service restored) | 5.6s |
| Total impact (impact start to alert resolved) | 30.0s |

Automated recovery counts only once consecutive health probes pass, so it can finish slightly after the alert resolved.

## Recovery objectives

| Objective | Target | Observed | Result |
|---|---|---|---|
| RTO (impact start to service restored) | 15m 00s | 5.6s | **met** |

## Facts reported by recovery steps

| Fact | Value |
|---|---|
| `restore_test_seconds` | 0.08 |
| `rows_order_items` | 5 |
| `rows_orders` | 5 |
| `snapshot` | orders-20261228T080903Z |
| `snapshot_age_seconds` | 1.1 |
| `snapshot_created_at` | 2026-12-28T08:09:03Z |

## Timeline (UTC)

| Time | Kind | Event |
|---|---|---|
| 2026-12-28T08:08:58.488Z | impact | Impact began (alert condition first true) |
| 2026-12-28T08:09:03.493Z | alert | BackupRestoreTestFailing fired (ticket); incident opened |
| 2026-12-28T08:09:03.493Z | automation | Playbook 'backup-refresh' selected (up to 1 attempt(s)) |
| 2026-12-28T08:09:03.494Z | automation | Recovery attempt 1 started |
| 2026-12-28T08:09:03.843Z | step | Take a fresh validated snapshot: ok (exit 0) |
| 2026-12-28T08:09:04.112Z | verify | Prove the new snapshot restores: passed (exit 0) |
| 2026-12-28T08:09:04.112Z | verify | Verification passed |
| 2026-12-28T08:09:04.112Z | mitigated | Service recovered by automation (attempt 1) |
| 2026-12-28T08:09:28.488Z | resolved | BackupRestoreTestFailing resolved; impact over |
| 2026-12-28T08:09:33.495Z | postmortem | Postmortem draft generated |

## Automated recovery

### Attempt 1: verified recovery

| Step | Result | Took | Detail |
|---|---|---|---|
| Take a fresh validated snapshot | ok | 0.35s | exit 0 |
| Prove the new snapshot restores | ok | 0.27s | exit 0 |

<details><summary>Step output</summary>

**Take a fresh validated snapshot**

```
snapshot written: orders-20261228T080903Z (5511 bytes, orders=5, order_items=5)
{"facts": {"snapshot": "orders-20261228T080903Z", "snapshot_created_at": "2026-12-28T08:09:03Z", "rows_orders": 5, "rows_order_items": 5}}
```

**Prove the new snapshot restores**

```
newest snapshot orders-20261228T080903Z restores and validates (0.08s, 1s old)
{"facts": {"snapshot": "orders-20261228T080903Z", "snapshot_age_seconds": 1.1, "restore_test_seconds": 0.08, "rows_order_items": 5, "rows_orders": 5}}
```

</details>

## Alert details

| Label | Value |
|---|---|
| `alertname` | BackupRestoreTestFailing |
| `autoremediate` | true |
| `environment` | local |
| `instance` | node-exporter:9100 |
| `job` | node |
| `service` | backups |
| `severity` | ticket |

Runbook: docs/runbooks/backup-restore-test.md

## Root cause and contributing factors

**TODO (human):** the automation knows the symptom and what restored service, not why it broke. Describe systems
and decisions, not people, and keep asking why until you reach something that can be fixed.

## What went well / what went poorly / where we got lucky

- Went well: automation restored service 0.6s after the alert, verified by health probes.
- **TODO (human):** add what the timeline cannot show.

## Action items

| Action | Type | Owner | Due |
|---|---|---|---|
| Find and fix what caused the failure in the first place | prevent | TODO | TODO |
