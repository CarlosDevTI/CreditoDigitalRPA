from django.contrib import admin

from .models import ApiAuditLog


@admin.register(ApiAuditLog)
class ApiAuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "endpoint",
        "method",
        "status_code",
        "duration_ms",
        "is_success",
        "cedula",
    )
    search_fields = ("request_id", "cedula", "endpoint", "error_code")
    list_filter = ("is_success", "status_code", "endpoint", "method")
    readonly_fields = [field.name for field in ApiAuditLog._meta.fields]
