import json
from pathlib import Path

selector = 'namespace="reliabilityops",service="order-api"'

datasource = {
    "type": "prometheus",
    "uid": "prometheus"
}

total = (
    f'sum(rate(http_requests_total{{{selector},'
    'status=~"2..|3..|5.."}[5m]))'
)

errors = (
    f'(sum(rate(http_requests_total{{{selector},'
    'status=~"5.."}[5m])) or vector(0))'
)

error_ratio = f'(({errors} / {total}) and ({total} > 0))'

availability = f'100 * (1 - {error_ratio})'

burn_rate = f'{error_ratio} / 0.001'

request_rate = f'sum(rate(http_requests_total{{{selector}}}[5m]))'


def latency(q):
    return (
        f'1000 * histogram_quantile({q}, '
        f'sum by (le) (rate(http_request_duration_seconds_bucket'
        f'{{{selector}}}[5m])))'
    )


panels = []


def panel(title, queries, unit, x, y, w, h,
          kind="timeseries", description=""):

    targets = []

    for i, (legend, query) in enumerate(queries):
        targets.append({
            "refId": chr(65 + i),
            "expr": query,
            "legendFormat": legend,
            "datasource": datasource,
            "instant": kind == "stat",
            "range": kind != "stat"
        })

    panels.append({
        "id": len(panels) + 1,
        "title": title,
        "description": description,
        "type": kind,
        "datasource": datasource,
        "gridPos": {"x": x, "y": y, "w": w, "h": h},
        "targets": targets,
        "fieldConfig": {
            "defaults": {"unit": unit},
            "overrides": []
        },
        "options": {
            "reduceOptions": {
                "calcs": ["lastNotNull"]
            }
        } if kind == "stat" else {}
    })


panel(
    "Healthy Scrape Targets",
    [("Healthy", f'sum(up{{{selector}}})')],
    "short", 0, 0, 6, 5, "stat"
)

panel(
    "Request Availability - 5m",
    [("Availability", availability)],
    "percent", 6, 0, 6, 5, "stat",
    "SLO: 99.9%. Excludes HTTP 4xx responses."
)

panel(
    "P95 Latency",
    [("P95", latency(0.95))],
    "ms", 12, 0, 6, 5, "stat"
)

panel(
    "Error Budget Burn Rate",
    [("Burn rate", burn_rate)],
    "short", 18, 0, 6, 5, "stat",
    "A value above 1 indicates budget consumption faster than target."
)

panel(
    "Request Throughput",
    [("Requests/sec", request_rate)],
    "reqps", 0, 5, 12, 8
)

panel(
    "HTTP 5xx Error Rate",
    [("Error percentage", f'100 * {error_ratio}')],
    "percent", 12, 5, 12, 8
)

panel(
    "API Response Latency",
    [
        ("P50", latency(0.50)),
        ("P95", latency(0.95)),
        ("P99", latency(0.99))
    ],
    "ms", 0, 13, 12, 8
)

panel(
    "SLO Error Budget Burn Rate",
    [("Burn rate", burn_rate), ("Target", "vector(1)")],
    "short", 12, 13, 12, 8
)

panel(
    "Application CPU Usage",
    [("CPU cores", 'sum(rate(container_cpu_usage_seconds_total{namespace="reliabilityops",container="order-api"}[5m]))')],
    "short", 0, 21, 12, 8
)

panel(
    "Application Memory Usage",
    [("Memory", 'sum(container_memory_working_set_bytes{namespace="reliabilityops",container="order-api"})')],
    "bytes", 12, 21, 12, 8
)

panel(
    "Deployment Replicas",
    [
        ("Available", 'kube_deployment_status_replicas_available{namespace="reliabilityops",deployment="order-api"}'),
        ("Desired", 'kube_deployment_spec_replicas{namespace="reliabilityops",deployment="order-api"}')
    ],
    "short", 0, 29, 24, 8
)


# Reliability-specific dashboard thresholds
thresholds = {
    "Healthy Scrape Targets": [
        {"color": "red", "value": None},
        {"color": "green", "value": 3}
    ],
    "Request Availability - 5m": [
        {"color": "red", "value": None},
        {"color": "orange", "value": 99},
        {"color": "green", "value": 99.9}
    ],
    "P95 Latency": [
        {"color": "green", "value": None},
        {"color": "orange", "value": 200},
        {"color": "red", "value": 300}
    ],
    "Error Budget Burn Rate": [
        {"color": "green", "value": None},
        {"color": "orange", "value": 1},
        {"color": "red", "value": 10}
    ]
}

for p in panels:
    if p["title"] in thresholds:
        p["fieldConfig"]["defaults"]["thresholds"] = {
            "mode": "absolute",
            "steps": thresholds[p["title"]]
        }
        p["options"]["colorMode"] = "value"

    if p["title"] == "Request Availability - 5m":
        p["fieldConfig"]["defaults"]["decimals"] = 2


dashboard = {
    "uid": "reliabilityops-sre",
    "title": "ReliabilityOps - SRE Dashboard",
    "tags": ["SRE", "Kubernetes", "ReliabilityOps"],
    "schemaVersion": 39,
    "version": 1,
    "editable": True,
    "refresh": "15s",
    "time": {
        "from": "now-15m",
        "to": "now"
    },
    "panels": panels
}

output = Path(__file__).parent / "sre-dashboard.json"
output.write_text(json.dumps(dashboard, indent=2))

print(f"Dashboard created: {output}")
print(f"Total panels: {len(panels)}")
