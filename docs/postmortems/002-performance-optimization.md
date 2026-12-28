# Performance Investigation: HPA Capacity Optimization

## Summary

The initial k6 load test exceeded the configured P95 latency target
of 300 milliseconds despite maintaining a zero request failure rate.

## Initial Findings

- Minimum replicas: 3
- Maximum replicas: 6
- CPU utilization target: 60% of requested CPU
- Observed peak HPA CPU utilization: 285% of requested CPU
- P95 latency: 375.85 ms
- Failed requests: 0
- Dropped iterations: 0

The HPA reached its configured replica ceiling while CPU utilization
remained above the scaling target.

CPU throttling was also observed, although the available measurements
do not establish throttling as the sole cause of increased latency.

## Corrective Action

The maximum replica count was increased from 6 to 10.

The same configured k6 workload was executed again to compare
application performance.

## Results

| Metric | Before | After |
|---|---:|---:|
| Maximum replicas | 6 | 10 |
| Average latency | 202.97 ms | 180.31 ms |
| P95 latency | 375.85 ms | 282.51 ms |
| Failed requests | 0 | 0 |
| Dropped iterations | 0 | 0 |
| Latency threshold | Failed | Passed |

Observed P95 latency improvement: 24.83%.

## Conclusion

Increasing the HPA replica ceiling improved observed application
latency and allowed the repeat test to pass all configured k6
thresholds.

CPU utilization still exceeded the target at maximum capacity,
indicating potential for additional resource and workload tuning.

The results are based on two local benchmark runs. Repeated
experiments would be required to establish statistical confidence.

## Future Improvements

- Repeat benchmarks under identical environmental conditions.
- Evaluate CPU requests and limits.
- Record per-pod CPU throttling.
- Compare resource-based and request-based autoscaling.
- Investigate latency distribution during scaling transitions.
