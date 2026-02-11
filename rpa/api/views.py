import logging
from time import perf_counter

from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import APIView

try:
    from drf_spectacular.utils import extend_schema
except Exception:  # pragma: no cover
    def extend_schema(*args, **kwargs):
        def decorator(view_func):
            return view_func

        return decorator

from linix_rpa_backend.exceptions import AppError
from rpa.api.serializers import (
    AhorrosResponseSerializer,
    CedulaValorInputSerializer,
    DocumentosSoporteResponseSerializer,
    LoteInputSerializer,
    LoteResponseSerializer,
)
from rpa.services.audit_service import AuditService
from rpa.services.oracle_service import RpaOracleService

logger = logging.getLogger(__name__)
_service_instance = None


def get_rpa_service() -> RpaOracleService:
    global _service_instance
    if _service_instance is None:
        _service_instance = RpaOracleService()
    return _service_instance


class BaseRpaAPIView(APIView):
    @staticmethod
    def _build_meta(request, started_at: float) -> dict:
        elapsed_ms = int((perf_counter() - started_at) * 1000)
        return {
            "api_version": settings.API_VERSION,
            "request_id": getattr(request, "request_id", "unknown"),
            "duration_ms": elapsed_ms,
        }

    @staticmethod
    def _audit(
        request,
        endpoint: str,
        payload: dict,
        response_payload: dict,
        status_code: int,
        started_at: float,
        is_success: bool,
        error_code: str = "",
        error_message: str = "",
    ) -> None:
        duration_ms = int((perf_counter() - started_at) * 1000)
        AuditService.log_call(
            request_id=getattr(request, "request_id", "unknown"),
            endpoint=endpoint,
            method=request.method,
            cedula=payload.get("cedula", ""),
            valor=payload.get("valor", ""),
            status_code=status_code,
            duration_ms=duration_ms,
            is_success=is_success,
            request_payload=payload,
            response_payload=response_payload,
            error_code=error_code,
            error_message=error_message,
        )


class DocumentosSoporteView(BaseRpaAPIView):
    @extend_schema(
        tags=["RPA"],
        request=CedulaValorInputSerializer,
        responses={200: DocumentosSoporteResponseSerializer},
    )
    def post(self, request):
        started_at = perf_counter()
        payload = {}
        endpoint = "/api/rpa/documentos-soporte/"

        try:
            serializer = CedulaValorInputSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            payload = serializer.validated_data

            rows = get_rpa_service().get_documentos_soporte(payload["cedula"], payload["valor"])
            response_payload = {
                "meta": self._build_meta(request, started_at),
                "rows": rows,
            }
            self._audit(request, endpoint, payload, response_payload, 200, started_at, True)
            logger.info(
                "documentos soporte ok",
                extra={
                    "request_id": getattr(request, "request_id", "unknown"),
                    "endpoint": endpoint,
                    "status_code": 200,
                    "duration_ms": response_payload["meta"]["duration_ms"],
                },
            )
            return Response(response_payload, status=200)
        except AppError as exc:
            self._audit(
                request,
                endpoint,
                payload,
                {},
                exc.status_code,
                started_at,
                False,
                error_code=exc.code,
                error_message=exc.message,
            )
            logger.warning(
                "documentos soporte controlled error",
                extra={
                    "request_id": getattr(request, "request_id", "unknown"),
                    "endpoint": endpoint,
                    "status_code": exc.status_code,
                },
            )
            raise
        except Exception as exc:
            self._audit(request, endpoint, payload, {}, 500, started_at, False, "internal_error", str(exc))
            logger.exception(
                "documentos soporte unexpected error",
                extra={
                    "request_id": getattr(request, "request_id", "unknown"),
                    "endpoint": endpoint,
                    "status_code": 500,
                },
            )
            raise


class AhorrosView(BaseRpaAPIView):
    @extend_schema(
        tags=["RPA"],
        request=CedulaValorInputSerializer,
        responses={200: AhorrosResponseSerializer},
    )
    def post(self, request):
        started_at = perf_counter()
        payload = {}
        endpoint = "/api/rpa/ahorros/"

        try:
            serializer = CedulaValorInputSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            payload = serializer.validated_data

            rows = get_rpa_service().get_ahorros(payload["cedula"], payload["valor"])
            response_payload = {
                "meta": self._build_meta(request, started_at),
                "rows": rows,
            }
            self._audit(request, endpoint, payload, response_payload, 200, started_at, True)
            logger.info(
                "ahorros ok",
                extra={
                    "request_id": getattr(request, "request_id", "unknown"),
                    "endpoint": endpoint,
                    "status_code": 200,
                    "duration_ms": response_payload["meta"]["duration_ms"],
                },
            )
            return Response(response_payload, status=200)
        except AppError as exc:
            self._audit(
                request,
                endpoint,
                payload,
                {},
                exc.status_code,
                started_at,
                False,
                error_code=exc.code,
                error_message=exc.message,
            )
            logger.warning(
                "ahorros controlled error",
                extra={
                    "request_id": getattr(request, "request_id", "unknown"),
                    "endpoint": endpoint,
                    "status_code": exc.status_code,
                },
            )
            raise
        except Exception as exc:
            self._audit(request, endpoint, payload, {}, 500, started_at, False, "internal_error", str(exc))
            logger.exception(
                "ahorros unexpected error",
                extra={
                    "request_id": getattr(request, "request_id", "unknown"),
                    "endpoint": endpoint,
                    "status_code": 500,
                },
            )
            raise


class LoteView(BaseRpaAPIView):
    @extend_schema(
        tags=["RPA"],
        request=LoteInputSerializer,
        responses={200: LoteResponseSerializer},
    )
    def post(self, request):
        started_at = perf_counter()
        payload = {}
        endpoint = "/api/rpa/lote/"

        try:
            serializer = LoteInputSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            payload = serializer.validated_data

            service_result = get_rpa_service().get_lote(payload["items"])
            response_payload = {
                "meta": self._build_meta(request, started_at),
                **service_result,
            }
            self._audit(request, endpoint, payload, response_payload, 200, started_at, True)
            logger.info(
                "lote processed",
                extra={
                    "request_id": getattr(request, "request_id", "unknown"),
                    "endpoint": endpoint,
                    "status_code": 200,
                    "duration_ms": response_payload["meta"]["duration_ms"],
                },
            )
            return Response(response_payload, status=200)
        except AppError as exc:
            self._audit(
                request,
                endpoint,
                payload,
                {},
                exc.status_code,
                started_at,
                False,
                error_code=exc.code,
                error_message=exc.message,
            )
            logger.warning(
                "lote controlled error",
                extra={
                    "request_id": getattr(request, "request_id", "unknown"),
                    "endpoint": endpoint,
                    "status_code": exc.status_code,
                },
            )
            raise
        except Exception as exc:
            self._audit(request, endpoint, payload, {}, 500, started_at, False, "internal_error", str(exc))
            logger.exception(
                "lote unexpected error",
                extra={
                    "request_id": getattr(request, "request_id", "unknown"),
                    "endpoint": endpoint,
                    "status_code": 500,
                },
            )
            raise
