import logging

from django.conf import settings

logger = logging.getLogger(__name__)


class AuditService:
    @staticmethod
    def log_call(
        *,
        request_id: str,
        endpoint: str,
        method: str,
        cedula: str,
        valor: str,
        status_code: int,
        duration_ms: int,
        is_success: bool,
        request_payload: dict,
        response_payload: dict,
        error_code: str = "",
        error_message: str = "",
    ) -> None:
        payload = {
            "request_id": request_id,
            "endpoint": endpoint,
            "method": method,
            "cedula": cedula,
            "valor": valor,
            "status_code": status_code,
            "duration_ms": duration_ms,
            "is_success": is_success,
            "error_code": error_code,
            "error_message": error_message,
            "request_payload": request_payload,
            "response_payload": response_payload,
        }

        if not settings.AUDIT_TO_DB:
            logger.info("audit_log", extra=payload)
            return

        try:
            from rpa.models import ApiAuditLog

            ApiAuditLog.objects.create(**payload)
        except Exception:
            logger.exception(
                "Failed to persist audit log",
                extra={
                    "request_id": request_id,
                    "endpoint": endpoint,
                    "status_code": status_code,
                },
            )
