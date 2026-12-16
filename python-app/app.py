import os
import socket
import time
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import Flask, jsonify, request
import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
APP_VERSION = os.getenv("APP_VERSION", "1.0")


def count_primes_for_duration(duration_seconds: float) -> tuple[int, float]:
    start = time.perf_counter()
    count = 0
    num = 2
    while (time.perf_counter() - start) < duration_seconds:
        is_prime = True
        limit = int(num ** 0.5) + 1
        for i in range(2, limit):
            if num % i == 0:
                is_prime = False
                break
        if is_prime:
            count += 1
        num += 1
    elapsed = round(time.perf_counter() - start, 2)
    return count, elapsed


@app.route("/api/message", methods=["GET"])
def api_message():
    return jsonify({
        "message": "Hello from Python v2.0!",
        "application": "Kubernetes homework"
    })


@app.route("/api/info", methods=["GET"])
def api_info():
    return jsonify({
        "hostname": socket.gethostname(),
        "version": APP_VERSION
    })


@app.route("/api/compute", methods=["GET"])
def api_compute():
    raw_seconds = request.args.get("seconds", default="5")
    try:
        seconds = float(raw_seconds)
    except ValueError:
        seconds = 5.0

    seconds = max(0.1, min(seconds, 15.0))
    result, elapsed = count_primes_for_duration(seconds)

    return jsonify({
        "hostname": socket.gethostname(),
        "execution_time": elapsed,
        "calculation": "prime numbers",
        "result": result
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


def send_single_request(url: str, compute_duration: float) -> str:
    try:
        resp = requests.get(
            f"{url}/api/compute",
            params={"seconds": compute_duration},
            timeout=compute_duration + 15
        )
        return f"HTTP {resp.status_code} | {resp.text.strip()}"
    except requests.RequestException as exc:
        return f"ERROR: {exc}"


def run_load_generator():
    backend_url = os.getenv("BACKEND_URL", "http://python-backend:5371").rstrip("/")
    request_interval = float(os.getenv("REQUEST_INTERVAL", "1"))
    compute_duration = float(os.getenv("COMPUTE_DURATION", "5"))
    concurrent_requests = int(os.getenv("CONCURRENT_REQUESTS", "3"))

    logger.info(
        "Starting load-generator -> target=%s, interval=%ss, duration=%ss, concurrency=%d",
        backend_url, request_interval, compute_duration, concurrent_requests
    )

    batch_num = 0
    while True:
        batch_num += 1
        logger.info("Batch #%d: sending %d concurrent requests...", batch_num, concurrent_requests)
        with ThreadPoolExecutor(max_workers=concurrent_requests) as executor:
            futures = [
                executor.submit(send_single_request, backend_url, compute_duration)
                for _ in range(concurrent_requests)
            ]
            for idx, future in enumerate(as_completed(futures), start=1):
                logger.info("Batch #%d [%d/%d]: %s", batch_num, idx, concurrent_requests, future.result())

        time.sleep(request_interval)


if __name__ == "__main__":
    mode = os.getenv("APP_MODE", "server").strip().lower()
    if mode == "load-generator":
        run_load_generator()
    elif mode == "server":
        app.run(host="0.0.0.0", port=5000, threaded=True)
    else:
        raise ValueError(f"Unknown APP_MODE: {mode}")
