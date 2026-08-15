import json
import logging
from datetime import datetime, timedelta, timezone

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def fetch_context(
    service_name: str,
    error_message: str,
    lookback_minutes: int = 30,
    limit: int = 50,
) -> list[str]:
    """
    Query Loki for recent error logs matching the service.
    Returns a list of log line strings.
    """
    loki_url = settings.LOKI_URL.rstrip("/")
    end = datetime.now(timezone.utc)
    start = end - timedelta(minutes=lookback_minutes)

    # LogQL: filter by service/job label and error level
    query = f'{{service="{service_name}"}} | json | level="error"'
    params = {
        "query": query,
        "start": int(start.timestamp() * 1e9),
        "end": int(end.timestamp() * 1e9),
        "limit": limit,
        "direction": "backward",
    }

    try:
        response = requests.get(
            f"{loki_url}/loki/api/v1/query_range",
            params=params,
            timeout=10,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Loki query failed: %s", exc)
        return [f"[loki unavailable] {error_message}"]

    data = response.json()
    lines: list[str] = []

    for stream in data.get("data", {}).get("result", []):
        for _ts, line in stream.get("values", []):
            lines.append(line)

    if not lines:
        # Fallback: broader query without json filter
        fallback_query = f'{{service="{service_name}"}}'
        params["query"] = fallback_query
        try:
            response = requests.get(
                f"{loki_url}/loki/api/v1/query_range",
                params=params,
                timeout=10,
            )
            response.raise_for_status()
            for stream in response.json().get("data", {}).get("result", []):
                for _ts, line in stream.get("values", []):
                    if error_message.lower() in line.lower() or "error" in line.lower():
                        lines.append(line)
        except requests.RequestException:
            pass

    if not lines:
        lines.append(f"[no loki logs found] service={service_name} error={error_message}")

    return lines


def parse_log_context(log_lines: list[str]) -> dict:
    """Extract structured fields from Loki log lines."""
    stack_trace = ""
    message = ""

    for line in log_lines:
        try:
            parsed = json.loads(line)
            message = parsed.get("message", message)
            stack_trace = parsed.get("stack_trace", stack_trace)
        except (json.JSONDecodeError, TypeError):
            if "Traceback" in line:
                stack_trace = line
            elif not message:
                message = line

    return {"message": message, "stack_trace": stack_trace, "raw_lines": log_lines}
