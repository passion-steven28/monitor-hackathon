from django.contrib import admin

from .models import Incident, PullRequest


class PullRequestInline(admin.StackedInline):
    model = PullRequest
    extra = 0
    readonly_fields = ("created_at",)


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ("id", "service_name", "status", "fingerprint", "created_at")
    list_filter = ("status", "service_name")
    search_fields = ("service_name", "error_message", "fingerprint")
    readonly_fields = ("created_at",)
    inlines = [PullRequestInline]


@admin.register(PullRequest)
class PullRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "incident", "branch_name", "url", "created_at")
    search_fields = ("branch_name", "url", "explanation")
    readonly_fields = ("created_at",)
