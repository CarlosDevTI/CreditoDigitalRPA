from datetime import datetime, timezone

from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

try:
    import oracledb
except Exception:  # pragma: no cover
    oracledb = None


class AppError(Exception):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    code = "internal_error"
    message = "Internal server error"

    def __init__(self, message: str | None = None, details: dict | None = None):
        super().__init__(message or self.message)
        self.message = message or self.message
        self.details = details or {}


class BusinessValidationError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "validation_error"
    message = "Validation error"


class OracleServiceError(AppError):
    status_code = status.HTTP_502_BAD_GATEWAY
    code = "oracle_error"
    message = "Oracle execution failed"


class UpstreamTimeoutError(AppError):
    status_code = status.HTTP_504_GATEWAY_TIMEOUT
    code = "oracle_timeout"
    message = "Oracle execution timeout"


def _meta(request) -> dict:
    return {
        "api_version": settings.API_VERSION,
        "request_id": getattr(request, "request_id", "unknown"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _error_payload(code: str, message: str, details: dict, request) -> dict:
    return {
        "meta": _meta(request),
        "error": {
            "code": code,
            "message": message,
            "details": details,
        },
    }


def custom_exception_handler(exc, context):
    request = context.get("request")

    if isinstance(exc, AppError):
        return Response(
            _error_payload(exc.code, exc.message, exc.details, request),
            status=exc.status_code,
        )

    if oracledb and isinstance(exc, oracledb.DatabaseError):
        return Response(
            _error_payload(
                "oracle_error",
                "Oracle execution failed",
                {"message": str(exc)},
                request,
            ),
            status=status.HTTP_502_BAD_GATEWAY,
        )

    if isinstance(exc, TimeoutError):
        return Response(
            _error_payload(
                "timeout_error",
                "Operation timeout",
                {"message": str(exc)},
                request,
            ),
            status=status.HTTP_504_GATEWAY_TIMEOUT,
        )

    response = drf_exception_handler(exc, context)
    if response is not None:
        default_code = {
            400: "validation_error",
            401: "authentication_error",
            403: "forbidden",
            404: "not_found",
            405: "method_not_allowed",
        }.get(response.status_code, "request_error")
        default_message = {
            400: "Validation error",
            401: "Authentication required",
            403: "Forbidden",
            404: "Resource not found",
            405: "Method not allowed",
        }.get(response.status_code, "Request error")

        details = response.data
        response.data = _error_payload(default_code, default_message, details, request)
        return response

    return Response(
        _error_payload(
            "internal_error",
            "Internal server error",
            {"message": str(exc)},
            request,
        ),
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
