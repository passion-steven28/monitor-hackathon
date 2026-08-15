import hashlib
import json
import logging

import requests
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework import generics
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Incident, IncidentStatus, PullRequest
from .serializers import IncidentSerializer
from .services import ai_client, email_client, github_client, loki_client

logger = logging.getLogger(__name__)


class IncidentListView(generics.ListAPIView):
    queryset = Incident.objects.all()
    serializer_class = IncidentSerializer


class IncidentDetailView(generics.RetrieveAPIView):
    queryset = Incident.objects.all()
    serializer_class = IncidentSerializer


def _extract_alert_fields(payload: dict) -> dict:
    """Best-effort parsing of Grafana unified alerting webhook payload."""
    alerts = payload.get("alerts") or []
    alert = alerts[0] if alerts else {}

    labels = alert.get("labels") or payload.get("commonLabels") or {}
    annotations = alert.get("annotations") or payload.get("commonAnnotations") or {}

    service_name = labels.get("service") or labels.get("job") or "unknown"
    error_message = (
        annotations.get("summary")
        or annotations.get("description")
        or labels.get("alertname")
        or alert.get("status", "Grafana alert received")
    )
    stack_trace = annotations.get("stack_trace", "")

    fingerprint_source = f"{service_name}:{error_message}"
    fingerprint = hashlib.sha256(fingerprint_source.encode()).hexdigest()[:16]

    return {
        "fingerprint": fingerprint,
        "service_name": service_name,
        "error_message": error_message,
        "stack_trace": stack_trace,
    }


def _notify_slack(message: str):
    webhook_url = settings.SLACK_WEBHOOK_URL
    if not webhook_url:
        return
    try:
        requests.post(webhook_url, json={"text": message}, timeout=5)
    except requests.RequestException as exc:
        logger.warning("Slack notify failed: %s", exc)


def _notify_email(incident, *, fix=None, pr_url=None, ai_error=None):
    try:
        email_client.send_incident_alert(incident, fix=fix, pr_url=pr_url, ai_error=ai_error)
    except Exception as exc:
        logger.warning("Email notify failed: %s", exc)


@csrf_exempt
@api_view(["POST"])
def grafana_webhook(request):
    """Grafana alert webhook → Loki context → AI fix → optional GitHub PR."""
    try:
        payload = request.data if isinstance(request.data, dict) else json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({"error": "Invalid JSON payload"}, status=400)

    fields = _extract_alert_fields(payload)

    incident, created = Incident.objects.get_or_create(
        fingerprint=fields["fingerprint"],
        defaults={
            "service_name": fields["service_name"],
            "error_message": fields["error_message"],
            "stack_trace": fields["stack_trace"],
            "status": IncidentStatus.NEW,
        },
    )

    if not created:
        incident.error_message = fields["error_message"]
        if fields["stack_trace"]:
            incident.stack_trace = fields["stack_trace"]
        incident.save(update_fields=["error_message", "stack_trace"])

    # Fetch log context from Loki
    log_lines = loki_client.fetch_context(fields["service_name"], fields["error_message"])
    parsed = loki_client.parse_log_context(log_lines)
    if parsed["stack_trace"] and not incident.stack_trace:
        incident.stack_trace = parsed["stack_trace"]
        incident.save(update_fields=["stack_trace"])

    # Generate fix via Gemini or DeepSeek
    try:
        fix = ai_client.generate_fix(fields["service_name"], log_lines, incident.id)
    except ValueError as exc:
        logger.warning("AI fix skipped: %s", exc)
        if created:
            _notify_email(incident, ai_error=str(exc))
        return Response(
            {
                "status": "incident_created",
                "incident_id": incident.id,
                "ai_status": "skipped",
                "ai_error": str(exc),
                "log_lines_found": len(log_lines),
            },
            status=201 if created else 200,
        )
    except Exception as exc:
        logger.exception("AI fix failed")
        _notify_email(incident, ai_error=str(exc))
        return Response(
            {
                "status": "incident_created",
                "incident_id": incident.id,
                "ai_status": "failed",
                "ai_error": str(exc),
                "log_lines_found": len(log_lines),
                "created": created,
            },
            status=201 if created else 200,
        )

    # Optional GitHub PR
    pr_url = None
    if settings.GITHUB_TOKEN and settings.GITHUB_REPO:
        try:
            pr_data = github_client.open_pr(fix, incident.id)
            pr_url = pr_data["url"]
            PullRequest.objects.update_or_create(
                incident=incident,
                defaults={
                    "url": pr_data["url"],
                    "branch_name": pr_data["branch_name"],
                    "explanation": fix.get("explanation", ""),
                },
            )
            incident.status = IncidentStatus.PR_CREATED
            incident.save(update_fields=["status"])
            _notify_slack(f"Auto-fix PR created for incident #{incident.id}: {pr_url}")
            if created:
                _notify_email(incident, fix=fix, pr_url=pr_url)
        except Exception as exc:
            logger.exception("GitHub PR failed")
            if created:
                _notify_email(incident, fix=fix, ai_error=f"GitHub PR failed: {exc}")
            return Response(
                {
                    "status": "fix_generated",
                    "incident_id": incident.id,
                    "explanation": fix.get("explanation"),
                    "fix_summary": fix.get("fix_summary"),
                    "github_error": str(exc),
                },
                status=200,
            )
    else:
        PullRequest.objects.update_or_create(
            incident=incident,
            defaults={
                "url": f"http://localhost:8000/api/incidents/{incident.id}/",
                "branch_name": fix.get("branch_name", f"fix/incident-{incident.id}"),
                "explanation": fix.get("explanation", ""),
            },
        )
        _notify_email(incident, fix=fix)

    return Response(
        {
            "status": "pr_created" if pr_url else "fix_generated",
            "incident_id": incident.id,
            "created": created,
            "url": pr_url,
            "explanation": fix.get("explanation"),
            "fix_summary": fix.get("fix_summary"),
            "provider": settings.AI_PROVIDER,
        },
        status=201 if created else 200,
    )


@api_view(["GET"])
def health_check(request):
    """Quick health + config check for demo debugging."""
    checks = {"django": "ok", "loki": "unknown", "ai_provider": settings.AI_PROVIDER}

    try:
        r = requests.get(f"{settings.LOKI_URL.rstrip('/')}/ready", timeout=3)
        checks["loki"] = "ok" if r.status_code == 200 else f"status_{r.status_code}"
    except requests.RequestException as exc:
        checks["loki"] = str(exc)

    checks["gemini_configured"] = bool(settings.GEMINI_API_KEY)
    checks["deepseek_configured"] = bool(settings.DEEPSEEK_API_KEY)
    checks["github_configured"] = bool(settings.GITHUB_TOKEN and settings.GITHUB_REPO)
    checks["resend_configured"] = bool(settings.RESEND_API_KEY and settings.RESEND_ALERT_EMAIL)

    return Response(checks)
