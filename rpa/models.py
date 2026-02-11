from django.db import models


class ApiAuditLog(models.Model):
    request_id = models.CharField(max_length=64, db_index=True)
    endpoint = models.CharField(max_length=128)
    method = models.CharField(max_length=10)
    cedula = models.CharField(max_length=20, blank=True)
    valor = models.CharField(max_length=32, blank=True)
    status_code = models.PositiveSmallIntegerField()
    duration_ms = models.PositiveIntegerField(default=0)
    is_success = models.BooleanField(default=True)
    error_code = models.CharField(max_length=64, blank=True)
    error_message = models.TextField(blank=True)
    request_payload = models.JSONField(default=dict, blank=True)
    response_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["endpoint", "created_at"]),
            models.Index(fields=["is_success", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.endpoint} {self.status_code} {self.request_id}"
