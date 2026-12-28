# Incident Postmortem: Order API Error Budget Burn

## Incident Summary

A controlled failure experiment was conducted against the Order API
to validate SLO monitoring, error budget calculations, alert detection,
and application recovery.

| Field | Details |
|---|---|
| Incident ID | REL-001 |
| Environment | Local Kind Kubernetes cluster |
| Incident type | Controlled application failure |
| Severity | Critical alert in test environment |
| Status | Resolved |
| Affected component | Order API |
| Production impact | None |

## Impact

During the two-minute incident phase:

- Total requests: 238
- Successful requests: 119
- Failed requests: 119
- Injected failure rate: 50%
- Observed five-minute availability: 67.22% at one snapshot
- Observed error budget burn rate: approximately 328x

All three Kubernetes application replicas remained healthy,
demonstrating that infrastructure health alone does not guarantee
successful application requests.

## Root Cause

HTTP 500 responses were deliberately generated through the
application's controlled failure-injection endpoint.

The experiment simulated an application-level reliability failure
while keeping the underlying infrastructure operational.

## Incident Timeline

| Phase | Event |
|---|---|
| Baseline | Normal application traffic generated |
| Failure injection | Alternating requests intentionally returned HTTP 500 |
| Detection | Prometheus detected increased error budget consumption |
| Alerting | OrderAPIErrorBudgetFastBurn entered firing state |
| Mitigation | Failure injection stopped |
| Recovery | 178 successful requests with zero failures |
| Resolution | Alert returned to inactive state |

Exact detection and recovery durations were not calculated for
this experiment.

## Detection

Prometheus recording rules calculated the application error ratio
over short observation windows.

The fast-burn alert evaluated both one-minute and five-minute
error ratios against the configured availability error budget.

Grafana visualized the decrease in request availability and
increase in error budget consumption.

## Resolution

The controlled failure injection was stopped.

Continuous healthy traffic confirmed that normal application
behavior had resumed.

This was a controlled manual mitigation, not an automated
application-level remediation.

## What Went Well

- Application metrics correctly captured HTTP failures.
- Prometheus detected rapid error budget consumption.
- Grafana provided visibility into the reliability degradation.
- Kubernetes replicas remained available.
- Recovery traffic completed without failures.

## Areas for Improvement

- Add external synthetic monitoring.
- Add notification delivery verification.
- Record exact incident detection and mitigation timestamps.
- Add longer SLO evaluation windows.
- Introduce automated application-level remediation with guardrails.

## Lessons Learned

Healthy pods do not necessarily indicate a healthy user experience.

Request-based SLIs and error budget monitoring provide additional
visibility beyond infrastructure availability checks.
