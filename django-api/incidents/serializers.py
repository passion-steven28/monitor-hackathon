from rest_framework import serializers

from .models import Incident, PullRequest


class PullRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = PullRequest
        fields = ["id", "url", "branch_name", "explanation", "created_at"]


class IncidentSerializer(serializers.ModelSerializer):
    pull_request = PullRequestSerializer(read_only=True)

    class Meta:
        model = Incident
        fields = [
            "id",
            "fingerprint",
            "service_name",
            "error_message",
            "stack_trace",
            "status",
            "created_at",
            "pull_request",
        ]
