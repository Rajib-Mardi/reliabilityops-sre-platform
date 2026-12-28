import socket
import time

from fastapi import FastAPI, Query, Request, HTTPException
from prometheus_client import Counter, Histogram, make_asgi_app

app = FastAPI(title="ReliabilityOps Order API", version="1.0.0")

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total order API requests",
    ["status"],
)

REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "Order API request latency",
    buckets=(0.01, 0.05, 0.1, 0.25, 0.3, 0.5, 1, 2, 5),
)

app.mount("/metrics", make_asgi_app())


@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    if request.url.path != "/api/orders":
        return await call_next(request)

    start = time.perf_counter()
    status = "500"

    try:
        response = await call_next(request)
        status = str(response.status_code)
        return response
    finally:
        REQUEST_COUNT.labels(status=status).inc()
        REQUEST_DURATION.observe(time.perf_counter() - start)


@app.get("/")
def root():
    return {
        "service": "reliabilityops-order-api",
        "version": "1.0.0",
        "pod": socket.gethostname(),
    }


@app.get("/healthz")
def health():
    return {"status": "healthy"}


@app.get("/readyz")
def readiness():
    return {"status": "ready"}


@app.get("/api/orders")
def orders(
    fail: bool = False,
    delay_ms: int = Query(default=0, ge=0, le=5000),
    cpu_ms: int = Query(default=0, ge=0, le=200),
):
    if delay_ms:
        time.sleep(delay_ms / 1000)

    if cpu_ms:
        deadline = time.thread_time() + cpu_ms / 1000
        while time.thread_time() < deadline:
            pass

    if fail:
        raise HTTPException(
            status_code=500,
            detail="Simulated service failure",
        )

    return {
        "status": "success",
        "order_id": 1001,
        "pod": socket.gethostname(),
    }
