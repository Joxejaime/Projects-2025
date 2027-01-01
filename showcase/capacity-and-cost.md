# Capacity and cost model (FutIn)

What the platform costs, what load it has been shown to carry, and what I would watch before moving it. Every input is a
number already published on the [FutIn page](4-fut-in.md), read from AWS on 2026-12-14 for 2026-12-07 to 2026-12-13 unless
stated. The derived figures are arithmetic on those inputs, shown so they can be checked. Decisions behind it:
[records 0001 to 0004](decisions/README.md).

## What it costs

| Window | Cost | Per day |
|---|---|---|
| 2026-11-11 to 2026-12-13 (33 days, dev only until 2026-12-10) | $17.30 | about $0.52 |
| 2026-11-11 to 2026-12-30 (50 days, read 2026-12-31) | $31.18 | about $0.62 |
| 2026-12-07 to 2026-12-13 (7 days) | $5.04 | about $0.72 |
| 2026-12-25 to 2026-12-31 (7 days, read 2027-01-01; the last day was still incomplete) | $5.41 | about $0.77 |
| Last three days, dev and production both running | about $0.98 a day | about $29 a month |
| 2026-12-15 to 2026-12-17, production running and dev stopped (read 2026-12-20) | $2.08 | about $0.69 |

The 7-day $5.04, by line:

| Line | $ | Share |
|---|---|---|
| EC2 compute | 2.58 | 51% |
| VPC (public IPv4 addresses) | 1.22 | 24% |
| EBS and other EC2 | 0.53 | 10% |
| CloudWatch | 0.33 | 7% |
| Route 53 | 0.30 | 6% |
| Cost Explorer queries | 0.09 | 2% |

(The lines sum to $5.05; the page rounds the total to $5.04.)

**What this says.** Almost all of it is fixed: hosts, addresses and monitoring exist whether or not anyone uses the app.
Per request it would be about $1.10 per thousand ($5.04 over 4,584 requests), but that number is an artifact of how little
traffic there is, and it would fall as traffic grows until the host runs out of CPU. The cost that moves with usage is zero
until then. All of the $31.18 to 2026-12-30 was covered by AWS credits, so nothing has been paid against the $35 budget.

**What pausing dev saves:** at most about $0.29 a day, or about $9 a month. That compares the three days above, when dev never ran, with
2026-12-12 and 2026-12-13, when both servers did. About $0.25 of it is EC2 compute and the rest is mostly dev's removed health check.
The disk and the public address are still billed while it is stopped. A week when dev is used saves less: over
2026-12-22 to 2026-12-30, with dev running about 10 hours in total, the bill averaged $0.79 a day, so the saving was about $0.19 a day, or about
$5.80 a month ([read 2027-01-01](evidence/aws-read-2027-01-01.md#what-dev-pausing-saves-measured-over-a-normal-period);
[0003](decisions/0003-dev-pauses-itself-when-idle.md)).

Not measured: what the switched-off next environment costs while it is on.

## What load it has carried

| Measure | Value |
|---|---|
| Requests, week to 2026-12-13 (dev 2,643, production 1,941) | 4,584, about 655 a day |
| Requests, week to 2026-12-31 (dev 86, production 5,089) | 5,175, about 739 a day |
| Busiest day, week to 2026-12-13 (2026-12-11) | 1,261 requests, about 0.015 a second on average |
| Busiest day so far, both environments (2026-12-31) | 3,211 requests, about 0.037 a second on average |
| Server errors | 0 in both weeks |
| Slower than 250 ms | Week to 2026-12-13: 115 of 4,584, so 97.5% under 250 ms. Week to 2026-12-31: 50 of 5,175, so 99.0% under 250 ms. The target is 95% |
| Host CPU, average / peak | Week to 2026-12-13: dev 3.5% / 29.9%; production 3.4% / 48.0%. Week to 2026-12-31: dev 4.0% / 43.7% (3 days with data); production 3.4% / 28.5% |
| Load test, 2026-11-30 (read-only, two public routes) | about 113,000 requests in 90 s, up to 1,365 a second, 0 errors, p99 25 ms at 12 clients, CPU about 75%, about 7 of 288 CPU credits used |

**What this says, and what it does not.** On cheap reads, the host handled about 37,000 times the busiest day's average
rate so far (1,365 against 0.037 a second, on 2026-12-31). That is a statement about reads on an idle host with the load generator sharing its CPU,
not a capacity figure for the product. Sign-in (slow password hashing), writes and database-heavy screens were not
load-tested, and they are what a match sign-up window actually does. The real limit is somewhere between "reads are
fine" and "a group opens sign-up at the same minute", and I have not measured it.

## Where the ceiling probably is

1. **CPU credits, not request volume.** A `t3.micro` runs at a baseline and spends credits above it. This is the signal
   to watch first. Load has not used it up: the `cpu-credits-low` alarm fires because a new server starts with 0 credits, on
   production's launch day and on the dev servers rebuilt in the 2026-12-21 drills, where one ran at a throttled 10% CPU.
   Dev has since moved to unlimited credit mode, which bills surplus credits instead of throttling; the alarm now watches those.
2. **Sign-in and write bursts**, untested (above).
3. **A single host.** One deploy shows about 7 s of 502; a stopped API is a full outage until restarted.

## When I will move to ECS and RDS

These conditions were written on 2026-11-07, before the first server existed, in FutIn's private decision record 0001. Any one of them is
enough, and the record says not to move before that:

| Condition | Where it stands on 2027-01-01 |
|---|---|
| The CPU credit alarm fires repeatedly, or the server needs more than a `t3.small` | Not met. The alarm has fired only on new servers, which start with no credits (production's launch day, and the dev rebuilds of 2026-12-21), never from load, and it has not fired since 2026-12-21 (alarm history read 2027-01-01). Production's CPU peaked at 28.5% in the week to 2026-12-31. Both servers are still a `t3.micro` |
| Real users depend on the app, and losing a day of data or a few minutes of downtime is no longer acceptable | Not met, and this one is a judgement. It is a closed test with 29 accounts, real testers on iPhone and Android (counted 2027-01-01, up from 20 on 2026-12-14); backups are nightly and a deploy costs about 7 s of errors |
| The app earns enough to cover about $40 to $50 a month of infrastructure | Not met. The paid plan is not on sale |

The migration guide, written on 2026-12-14, adds a planning figure: about 5,000 users, or sooner if CPU credits or memory run short. It
puts the next environment at about $45 to $55 a month at list prices.

Two signals would make me look at the conditions early, though neither is part of the decision: a week under 95% on the latency
objective, which no alarm watches, and a sign-in or write load test that fails on the real server.

Moving is rehearsed: switching the next environment on took about 12 minutes (mostly RDS), loading the newest verified backup
into RDS took 71 s with all 19 tables matching, and switching it off took about 6 minutes. It has not run over HTTPS, with
sign-in, under autoscaling or after a failed task, and production has no copy of it.

## Refresh

The [scorecard](../scripts/scorecard/README.md) regenerates the main tables on the FutIn page and the README from a dated snapshot. This
page is still written by hand: the check only catches some of the figures repeated here. Unless a line says
otherwise, the date at the top is the age of every figure on this page.

Back to the [portfolio README](../README.md).
