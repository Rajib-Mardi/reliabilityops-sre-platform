# Incident Postmortem: Failed Deployment and Automated Recovery

## Summary

An intentionally unavailable container image was deployed to
validate deployment failure detection and automated rollback.

## Failure Scenario

The deployment image was changed from:

    reliabilityops/order-api:v1

to:

    reliabilityops/order-api:rollback-demo-missing

The new replica entered ErrImageNeverPull.

Because the deployment used maxUnavailable: 0, the three existing
healthy application replicas remained available.

## Initial Attempt

An initial automation execution aborted at its preflight safety
check because the deployment was already configured with the
unavailable image.

The known healthy revision was restored manually before repeating
the experiment.

The original incomplete rollout attempt could not be fully
diagnosed using the available logs.

## Successful Retest

The Python automation performed the following operations:

1. Verified the dedicated local Kubernetes context.
2. Verified the existing application replicas were healthy.
3. Recorded the current healthy deployment revision.
4. Introduced the unavailable image.
5. Detected ProgressDeadlineExceeded.
6. Restored the previously verified healthy revision.
7. Verified the application image and healthy replica count.

## Measurements

| Metric | Result |
|---|---:|
| Failure detection time | 90.40 seconds |
| Rollback and verification | 0.16 seconds |
| Total experiment recovery time | 90.56 seconds |
| Successful requests | 1,460 |
| Failed requests | 0 |
| Final available replicas | 3 |

## Root Cause

The intentionally invalid image was unavailable to the local
container runtime.

The Kubernetes deployment could not complete its rollout before
the configured progress deadline.

## Lessons Learned

- Rolling update configuration can protect existing healthy replicas.
- Deployment failure requires detection and explicit remediation.
- Automated rollback requires a known healthy revision.
- Preflight validation prevents unsafe recovery operations.
- Application traffic must be monitored independently of rollout status.

The short rollback duration was possible because healthy replicas
were retained. It does not represent recovery from a complete
service outage.
