import subprocess
import json
import time
from datetime import datetime, timezone
from pathlib import Path

HOME = Path.home()

KUBECTL = [
    str(HOME / ".local/bin/kubectl-sre"),
    "--kubeconfig", str(HOME / ".kube/reliabilityops.yaml"),
    "--context", "kind-reliabilityops",
    "-n", "reliabilityops"
]

DEPLOYMENT = "order-api"
HEALTHY_IMAGE = "reliabilityops/order-api:v1"
BROKEN_IMAGE = "reliabilityops/order-api:rollback-demo-missing"


def log(message):
    timestamp = datetime.now(timezone.utc).isoformat()
    print(f"[{timestamp}] {message}", flush=True)


def kubectl(*args, check=True):
    return subprocess.run(
        KUBECTL + list(args),
        text=True,
        capture_output=True,
        check=check
    )


def deployment():
    result = kubectl(
        "get", "deployment", DEPLOYMENT, "-o", "json"
    )
    return json.loads(result.stdout)


def image_of(data):
    return next(
        c["image"]
        for c in data["spec"]["template"]["spec"]["containers"]
        if c["name"] == "order-api"
    )


def fully_healthy(data):
    desired = data["spec"]["replicas"]
    status = data["status"]

    return (
        desired >= 3
        and status.get("observedGeneration", 0)
        >= data["metadata"]["generation"]
        and status.get("availableReplicas", 0) == desired
        and status.get("readyReplicas", 0) == desired
        and status.get("updatedReplicas", 0) == desired
        and status.get("replicas", 0) == desired
    )


def main():
    context = kubectl("config", "current-context").stdout.strip()

    if context != "kind-reliabilityops":
        raise RuntimeError("Unsafe context. Aborting.")

    before = deployment()

    if image_of(before) != HEALTHY_IMAGE or not fully_healthy(before):
        raise RuntimeError("Initial deployment is not healthy.")

    revision = before["metadata"]["annotations"][
        "deployment.kubernetes.io/revision"
    ]

    log(f"Verified healthy revision: {revision}")
    log(f"Verified healthy image: {HEALTHY_IMAGE}")
    log("Pre-deployment checks passed")

    start = time.monotonic()

    log(f"Deploying invalid image: {BROKEN_IMAGE}")

    kubectl(
        "set", "image",
        f"deployment/{DEPLOYMENT}",
        f"order-api={BROKEN_IMAGE}"
    )

    log("Monitoring rollout progress")

    result = kubectl(
        "rollout", "status",
        f"deployment/{DEPLOYMENT}",
        "--timeout=150s",
        check=False
    )

    print(result.stdout, end="")
    print(result.stderr, end="")

    if result.returncode == 0:
        raise RuntimeError("Unexpected success of broken rollout.")

    failed = deployment()

    deadline_exceeded = any(
        condition["type"] == "Progressing"
        and condition["status"] == "False"
        and condition["reason"] == "ProgressDeadlineExceeded"
        for condition in failed["status"].get("conditions", [])
    )

    observed = (
        failed["status"].get("observedGeneration", 0)
        >= failed["metadata"]["generation"]
    )

    if (
        image_of(failed) != BROKEN_IMAGE
        or not observed
        or not deadline_exceeded
    ):
        raise RuntimeError(
            "Rollout failure not confirmed. Manual investigation required."
        )

    detection_time = time.monotonic() - start

    log(f"Failure detected after {detection_time:.2f}s")
    log("Reason: ProgressDeadlineExceeded")
    log(f"Automatically restoring revision {revision}")

    recovery_start = time.monotonic()

    rollback = kubectl(
        "rollout", "undo",
        f"deployment/{DEPLOYMENT}",
        f"--to-revision={revision}"
    )

    print(rollback.stdout, end="")

    recovery = kubectl(
        "rollout", "status",
        f"deployment/{DEPLOYMENT}",
        "--timeout=120s"
    )

    print(recovery.stdout, end="")

    final = deployment()

    if image_of(final) != HEALTHY_IMAGE or not fully_healthy(final):
        raise RuntimeError("Post-rollback verification failed.")

    recovery_time = time.monotonic() - recovery_start
    total_time = time.monotonic() - start

    log("ROLLBACK SUCCESSFUL")
    log(f"Restored image: {image_of(final)}")
    log(f"Available replicas: {final['status']['availableReplicas']}")
    log(f"Detection time: {detection_time:.2f}s")
    log(f"Rollback recovery time: {recovery_time:.2f}s")
    log(f"Total rollout and recovery time: {total_time:.2f}s")


if __name__ == "__main__":
    main()
