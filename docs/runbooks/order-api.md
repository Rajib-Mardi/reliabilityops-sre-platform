# Order API Operational Runbook

## Environment Safety

All operations must target the dedicated local Kind cluster.

```bash
alias ksre='kubectl --kubeconfig "$HOME/.kube/reliabilityops.yaml" --context kind-reliabilityops'

ksre config current-context
```

Expected context: kind-reliabilityops.

Never execute the failure experiments against production infrastructure.

## Application Health Investigation

```bash
ksre get deployment,pods,svc,hpa,pdb -n reliabilityops

ksre get pods -n reliabilityops -o wide

ksre get events -n reliabilityops --sort-by=.lastTimestamp

ksre logs deployment/order-api -n reliabilityops --tail=100
```

## High HTTP Error Rate

Symptoms:

- Increased HTTP 5xx responses.
- Reduced request availability.
- SLO fast-burn alert firing.

Check the Grafana dashboard, recent application logs, deployment
history, and Prometheus alerts.

Inspect the current image:

```bash
ksre get deployment order-api -n reliabilityops \
  -o jsonpath='{.spec.template.spec.containers[0].image}'
```

Confirm whether the error rate is related to a controlled experiment
before performing remediation.

Do not automatically restart pods for every application error alert.

## High Latency

```bash
ksre top pods -n reliabilityops

ksre top nodes

ksre get hpa -n reliabilityops

ksre describe hpa order-api-hpa -n reliabilityops
```

Investigate:

- CPU utilization and throttling.
- HPA scaling limits.
- Resource requests and limits.
- Workload distribution.
- Recent deployment changes.

## Failed Deployment

```bash
ksre rollout history deployment/order-api -n reliabilityops

ksre describe deployment order-api -n reliabilityops

ksre get pods -n reliabilityops
```

Verify an appropriate previous healthy revision before rollback:

```bash
ksre rollout history deployment/order-api \
  -n reliabilityops --revision=REVISION
```

Replace REVISION with the verified revision number.

```bash
ksre rollout undo deployment/order-api \
  -n reliabilityops --to-revision=REVISION

ksre rollout status deployment/order-api \
  -n reliabilityops --timeout=120s
```

Confirm the application image, readiness, replica count, and user traffic.

## Controlled Rollback Experiment

The repository contains automation/auto_rollback.py.

The script expects the dedicated kubectl-sre binary at
$HOME/.local/bin/kubectl-sre and the isolated project kubeconfig.

Run only when the local application is fully healthy:

```bash
python3 -u automation/auto_rollback.py
```

This command intentionally introduces a failed rollout.

## Monitoring Access

Use separate terminal sessions:

```bash
ksre port-forward svc/monitoring-grafana \
  -n monitoring 3000:80
```

```bash
ksre port-forward svc/monitoring-kube-prometheus-prometheus \
  -n monitoring 9090:9090
```

```bash
ksre port-forward svc/monitoring-kube-prometheus-alertmanager \
  -n monitoring 9093:9093
```

## Recovery Checklist

- Correct application image restored.
- Desired replicas available.
- Liveness and readiness checks passing.
- Application requests successful.
- Error rate and latency returning to expected levels.
- Relevant alerts resolved.
- Incident evidence preserved.
