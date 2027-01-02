> Run on 2027-01-02 at about 03:27 UTC, from Linux (WSL) on my machine, without Docker Desktop, over my home internet connection, against the same server as [the run from AWS](aws-checkout-latency-from-aws.md). The only one of five such runs that passed the steady-state check. Unedited output of `chaos/runner.py`. See [On AWS](../README.md#on-aws).

# Chaos experiment: checkout-latency-injection

**Verdict:** `HYPOTHESIS_FAILED` (failed checks: control route unaffected; client error ratio <= 0.01)

## Hypothesis
If /checkout gains 400 ms of extra latency, no request fails (the availability SLI stays clean) but the
checkout-latency SLI breaks because responses exceed the 300 ms threshold. This confirms the two SLIs measure
different failure modes and that the latency SLO, not the availability SLO, is the one that alerts.

## Measurements (client-side)
| Phase | Requests | Error ratio | Slow ratio | p50 | p95 |
|---|---|---|---|---|---|
| Steady state | 192 | 0.0% | 0.0% | 224 ms | 242 ms |
| During fault | 509 | 1.6% | 99.2% | 619 ms | 646 ms |
| Control route during fault (`/catalog`) | 102 | 2.9% | 3.9% | 217 ms | 244 ms |
| After clearing | 80 | 0.0% | 0.0% | 219 ms | 241 ms |

Server-side SLI bad-event ratio during the fault (from the service's own `/metrics`): **98.8%**.

Client errors by kind (by the phase in which the request was sent):
- during the fault: connect timeout 8
- control route during the fault: connect timeout 3

The service itself answered 99 `/catalog` requests during the fault; the client sent 102 and 3 of them failed. The service times a request from the start of its handler, so time spent before that (network, Docker, the listen queue) is not in its count of slow requests.

The failed control requests never connected, and the service did not count them: they were lost before the service, on the network path between the client and the server, not in the service.

Recovery: 3.5 s after the fault was cleared. The recovery check uses a 3 s sliding window, so it cannot report less than that: the fault itself is removed instantly.

## Checks
- PASS: fault visible to clients
- PASS: fault visible in the server-side SLI
- FAIL: control route unaffected
- PASS: recovered within the limit
- FAIL: client error ratio <= 0.01

## SLO projection
Observed bad-event ratio during the fault: **99.2%**, a burn rate of **99.2x** against a 99% objective.
If it persisted, the alert policies would behave as follows (simulated, one-minute resolution):

| Policy | Severity | Fires | After |
|---|---|---|---|
| FastBurn | page | yes | 9 min |
| ModerateBurn | page | yes | 25 min |
| SlowBurn | ticket | yes | 57 min |
| Drift | ticket | yes | 57 min |

Alerts the scenario expects to fire in the compose stack: CheckoutLatencyFastBurn.
