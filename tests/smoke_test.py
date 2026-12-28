import json
import os
import re
import time
import urllib.request
import urllib.error

BASE_URL = os.getenv(
    "BASE_URL", "http://127.0.0.1:18080"
)


def request(path):
    try:
        with urllib.request.urlopen(
            BASE_URL + path, timeout=10
        ) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


def expect(condition, message):
    if not condition:
        raise AssertionError(message)
    print(f"PASS: {message}", flush=True)


def wait_for_service():
    for _ in range(30):
        try:
            status, _ = request("/healthz")
            if status == 200:
                return
        except OSError:
            pass

        time.sleep(2)

    raise RuntimeError("Application did not become healthy")


wait_for_service()

# Test 1: Application identity
status, body = request("/")
expect(
    status == 200
    and json.loads(body)["service"] == "reliabilityops-order-api",
    "Application identity"
)

# Test 2: Liveness
status, body = request("/healthz")
expect(
    status == 200 and json.loads(body)["status"] == "healthy",
    "Liveness endpoint"
)

# Test 3: Readiness
status, body = request("/readyz")
expect(
    status == 200 and json.loads(body)["status"] == "ready",
    "Readiness endpoint"
)

# Test 4: Successful business request
status, body = request("/api/orders")
expect(
    status == 200
    and json.loads(body)["status"] == "success",
    "Order API successful response"
)

# Test 5: Controlled failure injection
status, body = request("/api/orders?fail=true")
expect(
    status == 500
    and json.loads(body)["detail"] == "Simulated service failure",
    "Controlled HTTP 500 failure injection"
)

# Test 6: Latency injection
status, _ = request("/api/orders?delay_ms=100")
expect(status == 200, "Latency injection endpoint")

# Test 7: CPU workload
status, _ = request("/api/orders?cpu_ms=50")
expect(status == 200, "CPU workload endpoint")

# Test 8: Input validation
status, _ = request("/api/orders?cpu_ms=999")
expect(status == 422, "Invalid CPU parameter rejected")

# Test 9: Metrics endpoint
status, metrics = request("/metrics/")
expect(status == 200, "Prometheus metrics endpoint")

# Test 10: Success and failure counters
counts = {
    code: float(value)
    for code, value in re.findall(
        r'^http_requests_total\{status="(\d+)"\}\s+(\S+)',
        metrics,
        re.MULTILINE
    )
}

expect(
    counts.get("200", 0) >= 3,
    "Successful requests recorded in metrics"
)

expect(
    counts.get("500", 0) >= 1,
    "Failed requests recorded in metrics"
)

expect(
    counts.get("422", 0) >= 1,
    "Validation failures recorded in metrics"
)

# Test 11: Latency histogram
expect(
    "http_request_duration_seconds_bucket" in metrics,
    "Request latency histogram available"
)

# Test 12: Service still healthy after failure
status, _ = request("/healthz")
expect(status == 200, "Service recovered after injected failure")

print("\nALL SMOKE TESTS PASSED")
