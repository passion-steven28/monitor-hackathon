"""Send incident alert emails via Resend (django-anymail)."""

import logging

from django.conf import settings
from django.core.mail import EmailMessage
from django.template.loader import render_to_string

from incidents.models import Incident

logger = logging.getLogger(__name__)


def send_incident_alert(
    incident: Incident,
    *,
    fix: dict | None = None,
    pr_url: str | None = None,
    ai_error: str | None = None,
) -> bool:
    """
    Send an HTML email when an incident is detected.
    Returns True if sent, False if skipped or misconfigured.
    """
    if not settings.RESEND_API_KEY:
        logger.info("RESEND_API_KEY not set, skipping email")
        return False

    if not settings.RESEND_ALERT_EMAIL:
        logger.warning("RESEND_ALERT_EMAIL not set, skipping email")
        return False

    dashboard_incident_url = f"{settings.DASHBOARD_URL.rstrip('/')}/incidents/{incident.id}"

    html_content = render_to_string(
        "emails/incident_alert.html",
        {
            "incident": incident,
            "fix": fix or {},
            "pr_url": pr_url,
            "ai_error": ai_error,
            "dashboard_url": settings.DASHBOARD_URL.rstrip("/"),
            "incident_url": dashboard_incident_url,
        },
    )

    subject = f"[Alert] {incident.service_name}: {incident.error_message[:80]}"

    message = EmailMessage(
        subject=subject,
        body=html_content,
        from_email=settings.RESEND_FROM_EMAIL,
        to=[settings.RESEND_ALERT_EMAIL],
    )
    message.content_subtype = "html"
    message.send(fail_silently=False)
    logger.info("Incident alert email sent for #%s to %s", incident.id, settings.RESEND_ALERT_EMAIL)
    return True
