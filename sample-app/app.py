"""Sample app with test UI, Loki logging, and Prometheus metrics for DDoS demo."""

import json
import logging
import os
import sys
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from flask import Flask, Response, jsonify, render_template_string, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)
logger = logging.getLogger(__name__)

LOKI_URL = os.getenv("LOKI_URL", "http://loki:3100")
SERVICE_NAME = os.getenv("SERVICE_NAME", "sample-app")
DJANGO_WEBHOOK_URL = os.getenv(
    "DJANGO_WEBHOOK_URL",
    "http://localhost:8000/api/webhooks/grafana/",
)
SELF_URL = os.getenv("SELF_URL", "http://127.0.0.1:5000")

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "endpoint"],
)
FLOOD_EVENTS = Counter("ddos_flood_events_total", "DDoS flood simulations started")

ERROR_SCENARIOS = {
    "checkout": RuntimeError("Demo error from sample-app - division by zero in checkout"),
    "payment": ValueError("NullPointerException in payment handler - amount is null"),
    "cart": KeyError("cart item missing - index out of range"),
    "auth": PermissionError("JWT token expired during checkout session"),
}


def push_to_loki(level: str, message: str, extra_labels: dict | None = None):
    labels = {"job": SERVICE_NAME, "service": SERVICE_NAME, "level": level}
    if extra_labels:
        labels.update(extra_labels)

    payload = {
        "streams": [
            {
                "stream": labels,
                "values": [[str(int(time.time() * 1e9)), message]],
            }
        ]
    }
    url = f"{LOKI_URL.rstrip('/')}/loki/api/v1/push"
    response = requests.post(url, json=payload, timeout=5)
    response.raise_for_status()


class LokiHandler(logging.Handler):
    def emit(self, record):
        try:
            push_to_loki(record.levelname.lower(), self.format(record))
        except Exception:
            pass


handler = LokiHandler()
handler.setFormatter(logging.Formatter("%(message)s"))
logging.getLogger().addHandler(handler)
logging.getLogger().setLevel(logging.INFO)


@app.before_request
def _track_request_start():
    request._prom_start = time.time()


@app.after_request
def _track_request_end(response):
    if request.path == "/metrics":
        return response
    endpoint = request.path
    status = str(response.status_code)
    REQUEST_COUNT.labels(request.method, endpoint, status).inc()
    if hasattr(request, "_prom_start"):
        REQUEST_LATENCY.labels(request.method, endpoint).observe(time.time() - request._prom_start)
    return response


def log_error_to_loki(error: Exception, extra: dict | None = None) -> dict:
    exc_type, exc_value, exc_tb = sys.exc_info()
    stack = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    error_msg = str(error)

    payload = {
        "level": "error",
        "message": error_msg,
        "stack_trace": stack,
        "service": SERVICE_NAME,
    }
    if extra:
        payload.update(extra)

    push_to_loki("error", json.dumps(payload), extra_labels={"level": "error"})
    return {"message": error_msg, "stack_trace": stack}


def notify_django_webhook(error_message: str, *, alertname: str = "SampleAppError") -> dict:
    run_id = uuid.uuid4().hex[:8]
    unique_summary = f"{error_message} [run-{run_id}]"
    payload = {
        "status": "firing",
        "alerts": [
            {
                "status": "firing",
                "labels": {"service": SERVICE_NAME, "alertname": alertname},
                "annotations": {
                    "summary": unique_summary,
                    "description": f"Triggered from sample-app (run-{run_id})",
                },
            }
        ],
    }
    response = requests.post(DJANGO_WEBHOOK_URL, json=payload, timeout=120)
    try:
        body = response.json()
    except ValueError:
        body = {"raw": response.text[:500]}
    return {"status_code": response.status_code, "body": body, "run_id": run_id}


def _run_flood(duration: int, workers: int, target_path: str):
    end = time.time() + duration
    url = f"{SELF_URL.rstrip('/')}{target_path}"

    def hit_once():
        try:
            requests.get(url, timeout=2)
        except requests.RequestException:
            pass

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = []
        while time.time() < end:
            for _ in range(workers):
                futures.append(pool.submit(hit_once))
            time.sleep(0.05)
        for future in as_completed(futures):
            future.result()


INDEX_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Sample App — Error Tester</title>
  <style>
    * { box-sizing: border-box; }
    body {
      font-family: Inter, system-ui, sans-serif;
      background: #0a0a0a;
      color: #fafafa;
      margin: 0;
      min-height: 100vh;
      padding: 2rem 1rem;
    }
    .wrap { max-width: 720px; margin: 0 auto; }
    h1 { font-size: 1.75rem; margin: 0 0 0.25rem; }
    p.sub { color: #a1a1aa; margin: 0 0 2rem; }
    .grid { display: grid; gap: 0.75rem; }
    button {
      width: 100%;
      text-align: left;
      padding: 1rem 1.25rem;
      border-radius: 10px;
      border: 1px solid #27272a;
      background: #18181b;
      color: #fafafa;
      cursor: pointer;
      font-size: 0.95rem;
      transition: border-color 0.15s, background 0.15s;
    }
    button:hover { border-color: #52525b; background: #1f1f23; }
    button:disabled { opacity: 0.6; cursor: wait; }
    button.primary { border-color: #ef4444; background: #450a0a; }
    button.primary:hover { background: #7f1d1d; }
    button.demo { border-color: #2563eb; background: #172554; }
    button.demo:hover { background: #1e3a8a; }
    button.flood { border-color: #f97316; background: #431407; }
    button.flood:hover { background: #7c2d12; }
    .label { font-weight: 600; display: block; margin-bottom: 0.25rem; }
    .hint { color: #a1a1aa; font-size: 0.85rem; }
    .section { margin-top: 1.5rem; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.08em; color: #71717a; }
    .links {
      display: flex;
      flex-wrap: wrap;
      gap: 0.75rem;
      margin-top: 2rem;
      padding-top: 1.5rem;
      border-top: 1px solid #27272a;
    }
    .links a { color: #93c5fd; text-decoration: none; font-size: 0.9rem; }
    .links a:hover { text-decoration: underline; }
    #result {
      margin-top: 1.5rem;
      padding: 1rem;
      border-radius: 10px;
      background: #18181b;
      border: 1px solid #27272a;
      font-family: ui-monospace, monospace;
      font-size: 0.8rem;
      white-space: pre-wrap;
      word-break: break-word;
      display: none;
    }
    #result.ok { border-color: #166534; }
    #result.err { border-color: #991b1b; }
    .status { color: #71717a; font-size: 0.85rem; margin-bottom: 1rem; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Sample App Tester</h1>
    <p class="sub">Test app errors (Loki) and DDoS traffic spikes (Prometheus → Grafana alert).</p>
    <p class="status">Service: <strong>{{ service }}</strong> · Loki · Prometheus /metrics</p>

    <p class="section">Application errors</p>
    <div class="grid">
      <button class="demo" data-action="full" data-scenario="checkout">
        <span class="label">Full demo pipeline</span>
        <span class="hint">Loki → Django webhook → AI fix → email</span>
      </button>
      <button class="primary" data-action="loki" data-scenario="checkout">
        <span class="label">RuntimeError — checkout</span>
        <span class="hint">Loki only</span>
      </button>
      <button data-action="loki" data-scenario="payment">
        <span class="label">ValueError — payment</span>
        <span class="hint">Loki only</span>
      </button>
    </div>

    <p class="section">Cyber ops — DDoS simulation</p>
    <div class="grid">
      <button class="flood" id="flood-btn">
        <span class="label">Simulate DDoS flood (20s)</span>
        <span class="hint">Spikes request rate → Prometheus → Grafana alert → Django webhook</span>
      </button>
    </div>

    <div id="result"></div>

    <div class="links">
      <a href="http://localhost:3001" target="_blank">Dashboard</a>
      <a href="http://localhost:9090" target="_blank">Prometheus</a>
      <a href="http://localhost:3000" target="_blank">Grafana</a>
      <a href="/metrics" target="_blank">Metrics</a>
    </div>
  </div>

  <script>
    const result = document.getElementById('result');
    document.querySelectorAll('button[data-action]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const action = btn.dataset.action;
        const scenario = btn.dataset.scenario;
        btn.disabled = true;
        result.style.display = 'block';
        result.className = '';
        result.textContent = 'Running...';
        try {
          const res = await fetch(`/api/trigger?action=${action}&scenario=${scenario}`, { method: 'POST' });
          const data = await res.json();
          result.className = res.ok ? 'ok' : 'err';
          result.textContent = JSON.stringify(data, null, 2);
        } catch (err) {
          result.className = 'err';
          result.textContent = String(err);
        } finally {
          btn.disabled = false;
        }
      });
    });

    document.getElementById('flood-btn').addEventListener('click', async (btn) => {
      const el = btn.currentTarget;
      el.disabled = true;
      result.style.display = 'block';
      result.className = '';
      result.textContent = 'Starting DDoS simulation for 20 seconds...';
      try {
        const res = await fetch('/api/flood?duration=20&workers=30', { method: 'POST' });
        const data = await res.json();
        result.className = res.ok ? 'ok' : 'err';
        result.textContent = JSON.stringify(data, null, 2);
      } catch (err) {
        result.className = 'err';
        result.textContent = String(err);
      } finally {
        el.disabled = false;
      }
    });
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(INDEX_HTML, service=SERVICE_NAME, loki_url=LOKI_URL)


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "loki_url": LOKI_URL, "service": SERVICE_NAME})


@app.route("/error")
def trigger_error_legacy():
    return _handle_trigger("loki", "checkout")


@app.route("/api/trigger", methods=["POST"])
def api_trigger():
    action = request.args.get("action", "loki")
    scenario = request.args.get("scenario", "checkout")
    return _handle_trigger(action, scenario)


@app.route("/api/flood", methods=["POST"])
def api_flood():
    duration = min(int(request.args.get("duration", 20)), 60)
    workers = min(int(request.args.get("workers", 30)), 100)
    run_id = uuid.uuid4().hex[:8]

    FLOOD_EVENTS.inc()
    log_error_to_loki(
        RuntimeError(f"DDoS simulation started - {workers} workers for {duration}s"),
        extra={"attack_type": "ddos", "run_id": run_id, "workers": workers, "duration": duration},
    )

    thread = threading.Thread(
        target=_run_flood,
        args=(duration, workers, "/health"),
        daemon=True,
    )
    thread.start()

    return jsonify(
        {
            "status": "flood_started",
            "run_id": run_id,
            "duration_seconds": duration,
            "workers": workers,
            "message": "Traffic spike running. Grafana should alert within ~1 min if RPS > 15.",
            "prometheus_query": 'sum(rate(http_requests_total{job="sample-app"}[1m]))',
        }
    )


def _handle_trigger(action: str, scenario: str):
    error = ERROR_SCENARIOS.get(scenario)
    if error is None:
        return jsonify({"status": "error", "detail": f"Unknown scenario: {scenario}"}), 400

    try:
        try:
            raise error
        except (RuntimeError, ValueError, KeyError, PermissionError):
            logged = log_error_to_loki(error)
    except requests.RequestException as exc:
        return jsonify({"status": "loki_failed", "detail": str(exc)}), 502

    response = {
        "status": "error_logged",
        "scenario": scenario,
        "message": logged["message"],
        "loki": "ok",
    }

    if action == "full":
        try:
            webhook = notify_django_webhook(logged["message"])
            response["webhook"] = webhook
            response["run_id"] = webhook.get("run_id")
            body = webhook.get("body") or {}
            response["status"] = "pipeline_triggered"
            response["incident_id"] = body.get("incident_id")
            response["ai_status"] = body.get("ai_status") or body.get("status")
            return jsonify(response), 200
        except requests.RequestException as exc:
            response["webhook_error"] = str(exc)
            response["status"] = "webhook_failed"
            return jsonify(response), 502

    return jsonify(response), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
