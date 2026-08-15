from django.db import models


class IncidentStatus(models.TextChoices):
    NEW = "new", "New"
    PR_CREATED = "pr_created", "PR Created"
    IGNORED = "ignored", "Ignored"


class Incident(models.Model):
    fingerprint = models.CharField(max_length=64, db_index=True)
    service_name = models.CharField(max_length=255)
    error_message = models.TextField()
    stack_trace = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=IncidentStatus.choices,
        default=IncidentStatus.NEW,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.service_name}: {self.error_message[:80]}"


class PullRequest(models.Model):
    incident = models.OneToOneField(
        Incident,
        on_delete=models.CASCADE,
        related_name="pull_request",
    )
    url = models.URLField()
    branch_name = models.CharField(max_length=255)
    explanation = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"PR for incident #{self.incident_id}: {self.branch_name}"
