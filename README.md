# ReliabilityOps — Kubernetes SRE Platform

[![ReliabilityOps CI](https://github.com/Rajib-Mardi/reliabilityops-sre-platform/actions/workflows/ci.yaml/badge.svg)](https://github.com/Rajib-Mardi/reliabilityops-sre-platform/actions/workflows/ci.yaml)

A production-inspired Site Reliability Engineering platform demonstrating
observability, SLO-driven alerting, horizontal autoscaling, performance
optimization, chaos engineering, and automated deployment recovery
on Kubernetes.

## Project Objectives

- Monitor application reliability using SLIs, SLOs, and error budgets.
- Detect application incidents through Prometheus alerting rules.
- Visualize application and infrastructure metrics in Grafana.
- Scale workloads dynamically based on CPU utilization.
- Validate service resilience through controlled failure experiments.
- Automatically recover failed Kubernetes deployments.
- Continuously validate application changes using GitHub Actions.

## Architecture

```mermaid
flowchart TD
    GitHub[GitHub Repository] --> CI[GitHub Actions CI]
    CI --> Build[Docker Build and Smoke Tests]

    Load[k6 Load Generator] --> SVC[Kubernetes ClusterIP Service]

    subgraph K8s[Three-Node Kind Kubernetes Cluster]
        SVC --> P1[Order API Pod 1]
        SVC --> P2[Order API Pod 2]
        SVC --> P3[Order API Pod 3]

        MS[Metrics Server] --> HPA[Horizontal Pod Autoscaler]
        HPA --> DEP[Order API Deployment]
        DEP --> P1
        DEP --> P2
        DEP --> P3

        P1 --> PROM[Prometheus]
        P2 --> PROM
        P3 --> PROM

        PROM --> Grafana[Grafana Dashboard]
        PROM --> SLO[SLO and Alerting Rules]
        SLO --> AM[Alertmanager]

        Recovery[Python Rollback Automation] --> DEP
    end
```

The rollback automation independently monitors Kubernetes rollout status
and restores a previously verified healthy revision when a rollout exceeds
its progress deadline.

## Technology Stack

| Component | Technology |
|---|---|
| Application | Python, FastAPI |
| Containerization | Docker |
| Container orchestration | Kubernetes, Kind |
| Monitoring | Prometheus |
| Visualization | Grafana |
| Alerting | Alertmanager |
| Resource metrics | Metrics Server |
| Autoscaling | Kubernetes HPA |
| Performance testing | k6 |
| Incident recovery | Python |
| Continuous integration | GitHub Actions |
| Configuration management | Helm, Kubernetes manifests |

## Reliability Objectives

| Objective | Target |
|---|---|
| Request-based availability | 99.9% |
| Error budget | 0.1% |
| P95 latency | Under 300 ms |
| Minimum application replicas | 3 |
| Maximum application replicas | 10 |
| Target CPU utilization | 60% of CPU requests |

The availability target is evaluated using application request metrics.
Short-window lab measurements are not evidence of long-term production
SLO compliance.

## Observability

The custom Grafana dashboard provides 11 panels covering:

- Healthy Prometheus scrape targets
- Request availability
- Request throughput
- HTTP 5xx error rate
- P50, P95, and P99 request latency
- Error budget burn rate
- Application CPU utilization
- Application memory utilization
- Desired and available deployment replicas

Prometheus alerting rules include:

- OrderAPIErrorBudgetFastBurn
- OrderAPIHighLatency
- OrderAPIReplicasUnavailable
- OrderAPIMonitoringUnavailable

## Performance Engineering

A controlled k6 load test was conducted before and after increasing
the maximum HPA replica limit from 6 to 10.

| Metric | Baseline | Optimized |
|---|---:|---:|
| Maximum replicas | 6 | 10 |
| Average latency | 202.97 ms | 180.31 ms |
| P95 latency | 375.85 ms | 282.51 ms |
| Maximum latency | 1.01 s | 638.05 ms |
| Total requests | 1,635 | 1,634 |
| Failed requests | 0 | 0 |
| Dropped iterations | 0 | 0 |
| k6 latency threshold | Failed | Passed |

**Observed P95 latency improvement: 24.83%.**

The optimized configuration passed all configured k6 thresholds
in the repeat experiment. These findings represent two controlled
local benchmark runs rather than a statistically established
production performance improvement.

## Incident Simulation

Application failures were injected using the Order API's
controlled failure endpoint.

Results:

- 238 requests during the incident.
- 119 successful requests.
- 119 failed requests.
- 50% injected request failure rate.
- Approximately 328x observed error budget burn rate.
- Prometheus fast-burn alert firing verified.
- 178 successful recovery-phase requests with zero failures.

## Chaos Engineering

One application pod was intentionally deleted during continuous traffic.

| Metric | Result |
|---|---:|
| Deleted application pods | 1 |
| Replacement pod readiness | Approximately 5 seconds |
| Healthy replicas restored | 3 |
| Successful requests | 583 |
| Failed requests | 0 |

Kubernetes automatically reconciled the desired replica count.

## Automated Deployment Recovery

A Python automation script deliberately deploys an unavailable
container image, detects ProgressDeadlineExceeded, and restores
the last verified healthy deployment revision.

| Metric | Result |
|---|---:|
| Failure detection time | 90.40 seconds |
| Rollback and verification time | 0.16 seconds |
| Total rollout and recovery time | 90.56 seconds |
| Successful requests | 1,460 |
| Failed requests | 0 |
| Available replicas after rollback | 3 |

The fast rollback was possible because the original healthy replicas
remained available throughout the failed rollout.

The measured rollback time is not an outage recovery time.
No request failures were observed in this experiment.

## Continuous Integration

GitHub Actions automatically validates:

- Python source code
- Grafana dashboard JSON
- Docker image builds
- Non-root container execution
- Liveness and readiness endpoints
- Successful API responses
- Controlled failure injection
- Prometheus request counters and latency histogram
- Input validation

The initial CI workflow completed successfully in 18 seconds.

## Repository Structure

```text
reliabilityops-sre-platform/
├── .github/workflows/
│   └── ci.yaml
├── app/
│   ├── Dockerfile
│   ├── main.py
│   └── requirements.txt
├── automation/
│   └── auto_rollback.py
├── infrastructure/
│   ├── kind/
│   └── metrics-server/
├── kubernetes/
│   ├── deployment.yaml
│   ├── hpa.yaml
│   ├── namespace.yaml
│   ├── pdb.yaml
│   └── service.yaml
├── load-testing/
├── observability/
│   ├── grafana/
│   ├── helm/
│   └── prometheus/
├── tests/
│   └── smoke_test.py
└── docs/
```

## Quick Start

### Prerequisites

- Docker
- Kind
- Compatible kubectl client
- Helm
- Python 3

### Create an isolated Kubernetes cluster

```bash
kind create cluster \
  --name reliabilityops \
  --config infrastructure/kind/cluster.yaml \
  --kubeconfig "$HOME/.kube/reliabilityops.yaml"
```

Use a dedicated kubeconfig for all project operations.

```bash
alias ksre='kubectl --kubeconfig "$HOME/.kube/reliabilityops.yaml" --context kind-reliabilityops'

ksre get nodes
```

### Build and deploy the application

```bash
docker build -t reliabilityops/order-api:v1 ./app

kind load docker-image reliabilityops/order-api:v1 \
  --name reliabilityops

ksre apply -f kubernetes/namespace.yaml
ksre apply -f kubernetes/deployment.yaml
ksre apply -f kubernetes/service.yaml
ksre apply -f kubernetes/pdb.yaml

ksre rollout status deployment/order-api -n reliabilityops
```

### Access the API

```bash
ksre port-forward svc/order-api -n reliabilityops 8080:8000
```

Open http://localhost:8080/docs for interactive API documentation.

Helm configuration and Kubernetes manifests for the observability
stack, Metrics Server, autoscaling, and load testing are provided
in their respective directories.

## Security and Operational Guardrails

- Dedicated local Kubernetes context.
- Non-root application container.
- Resource requests and limits.
- Readiness and liveness probes.
- PodDisruptionBudget.
- Rolling updates with zero permitted unavailable replicas.
- Disabled application service-account token mounting.
- Rollback safety checks before deployment mutation.

## Scope and Limitations

This project is a local SRE engineering lab, not a production deployment.

The failure-injection endpoints are intended for controlled testing
and must not be exposed publicly in production.

The local Metrics Server configuration uses insecure kubelet TLS
for Kind compatibility. Production environments require proper
certificate verification.

The rollback script targets the dedicated Kind environment and
requires its configured kubectl client path. It is not a
general-purpose production recovery controller.

Prometheus request-based availability does not capture every possible
external network failure. External synthetic monitoring would provide
additional coverage.


## Engineering Case Studies

- [SLO Violation and Error Budget Burn](docs/postmortems/001-error-budget-burn.md)
- [Performance Optimization Investigation](docs/postmortems/002-performance-optimization.md)
- [Automated Deployment Recovery](docs/postmortems/003-deployment-recovery.md)
- [Order API Operational Runbook](docs/runbooks/order-api.md)


## Experiment Evidence

The following logs contain measurements from the local reliability experiments.

| Experiment | Evidence |
|---|---|
| Baseline performance | [k6 baseline results](docs/evidence/k6-baseline-results.txt) |
| Optimized performance | [k6 optimized results](docs/evidence/k6-optimized-results.txt) |
| Pod self-healing | [Chaos recovery results](docs/evidence/chaos-pod-recovery.txt) |
| Automated rollback | [Rollback execution logs](docs/evidence/automated-rollback-retest.txt) |
| Rollback availability | [Continuous traffic results](docs/evidence/rollback-traffic-results.txt) |
| CI validation | [Successful GitHub Actions run](https://github.com/Rajib-Mardi/reliabilityops-sre-platform/actions/runs/52376093537) |

## Future Improvements

- External synthetic monitoring and notification integrations
- Centralized logging and distributed tracing
- GitOps-based continuous delivery
- Automated Kubernetes integration testing in CI
- Multi-window production SLO alerting
- Persistent monitoring storage
- Infrastructure provisioning with Terraform

## Author

Rajib Mardi

DevOps and Cloud Infrastructure Engineer

## License

MIT
