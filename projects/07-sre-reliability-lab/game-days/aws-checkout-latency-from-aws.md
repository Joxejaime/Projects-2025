> Run on 2027-01-02 at about 03:34 UTC, from a client on a second `t3.small` in AWS `us-east-2`, with 90 ms of delay added to what it sends, against the demo service on another `t3.small` there. First of three runs; the other two also held, with 0 failed requests. Unedited output of `chaos/runner.py`. See [On AWS](../README.md#on-aws).

# Chaos experiment: checkout-latency-injection

**Verdict:** `HYPOTHESIS_HELD`

## Hypothesis
If /checkout gains 400 ms of extra latency, no request fails (the availability SLI stays clean) but the
checkout-latency SLI breaks because responses exceed the 300 ms threshold. This confirms the two SLIs measure
different failure modes and that the latency SLO, not the availability SLO, is the one that alerts.

## Measurements (client-side)
| Phase | Requests | Error ratio | Slow ratio | p50 | p95 |
|---|---|---|---|---|---|
| Steady state | 194 | 0.0% | 0.0% | 223 ms | 241 ms |
| During fault | 509 | 0.0% | 99.0% | 623 ms | 640 ms |
| Control route during fault (`/catalog`) | 102 | 0.0% | 0.0% | 220 ms | 240 ms |
| After clearing | 79 | 0.0% | 0.0% | 224 ms | 241 ms |

Server-side SLI bad-event ratio during the fault (from the service's own `/metrics`): **99.0%**.

The service itself answered 102 `/catalog` requests during the fault; the client sent 102 and 0 of them failed. The service times a request from the start of its handler, so time spent before that (network, Docker, the listen queue) is not in its count of slow requests.

Recovery: 3.4 s after the fault was cleared. The recovery check uses a 3 s sliding window, so it cannot report less than that: the fault itself is removed instantly.

## Checks
- PASS: fault visible to clients
- PASS: fault visible in the server-side SLI
- PASS: control route unaffected
- PASS: recovered within the limit
- PASS: client error ratio <= 0.01

## SLO projection
Observed bad-event ratio during the fault: **99.0%**, a burn rate of **99.0x** against a 99% objective.
If it persisted, the alert policies would behave as follows (simulated, one-minute resolution):

| Policy | Severity | Fires | After |
|---|---|---|---|
| FastBurn | page | yes | 9 min |
| ModerateBurn | page | yes | 25 min |
| SlowBurn | ticket | yes | 57 min |
| Drift | ticket | yes | 57 min |

Alerts the scenario expects to fire in the compose stack: CheckoutLatencyFastBurn.
