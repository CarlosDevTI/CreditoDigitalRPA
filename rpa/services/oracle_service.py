from decimal import Decimal, InvalidOperation
from typing import Any

from django.conf import settings

from linix_rpa_backend.exceptions import BusinessValidationError, OracleServiceError, UpstreamTimeoutError
from rpa.repositories.oracle_repository import OracleRepository, OracleRepositoryError, OracleRepositoryTimeoutError


class RpaOracleService:
    def __init__(self, repository: OracleRepository | None = None):
        self.repository = repository or OracleRepository()

    def get_documentos_soporte(self, cedula: str, valor: str) -> list[dict[str, str]]:
        self._validate_inputs(cedula, valor)
        try:
            rows = self.repository.execute_procedure(
                settings.ORACLE_PROCEDURE_DOCUMENTOS,
                cedula,
                valor,
            )
        except OracleRepositoryTimeoutError as exc:
            raise UpstreamTimeoutError(str(exc), details={"procedure": settings.ORACLE_PROCEDURE_DOCUMENTOS}) from exc
        except OracleRepositoryError as exc:
            raise OracleServiceError(
                str(exc),
                details={"procedure": settings.ORACLE_PROCEDURE_DOCUMENTOS, "ora_code": exc.code},
            ) from exc

        return [
            {
                "ds": self._pick_value(row, ["ds"]),
                "k_numdoc": self._pick_value(row, ["k_numdoc", "numdoc"]),
                "valor": self._pick_value(row, ["valor"], fallback=valor),
                "cr": self._pick_value(row, ["cr"]),
            }
            for row in rows
        ]

    def get_ahorros(self, cedula: str, valor: str) -> list[dict[str, str]]:
        self._validate_inputs(cedula, valor)
        try:
            rows = self.repository.execute_procedure(
                settings.ORACLE_PROCEDURE_AHORROS,
                cedula,
                valor,
            )
        except OracleRepositoryTimeoutError as exc:
            raise UpstreamTimeoutError(str(exc), details={"procedure": settings.ORACLE_PROCEDURE_AHORROS}) from exc
        except OracleRepositoryError as exc:
            raise OracleServiceError(
                str(exc),
                details={"procedure": settings.ORACLE_PROCEDURE_AHORROS, "ora_code": exc.code},
            ) from exc

        return [
            {
                "a_numcta": self._pick_value(row, ["a_numcta", "numcta"]),
                "db": self._pick_value(row, ["db"]),
                "valor": self._pick_value(row, ["valor"], fallback=valor),
            }
            for row in rows
        ]

    def get_lote(self, items: list[dict[str, str]]) -> dict[str, list[dict[str, Any]]]:
        documentos_result = []
        ahorros_result = []

        for item in items:
            cedula = item["cedula"]
            valor = item["valor"]

            doc_entry = {"cedula": cedula, "valor": valor, "rows": [], "error": None}
            ah_entry = {"cedula": cedula, "valor": valor, "rows": [], "error": None}

            try:
                doc_entry["rows"] = self.get_documentos_soporte(cedula, valor)
            except Exception as exc:
                doc_entry["error"] = self._serialize_item_error(exc)

            try:
                ah_entry["rows"] = self.get_ahorros(cedula, valor)
            except Exception as exc:
                ah_entry["error"] = self._serialize_item_error(exc)

            documentos_result.append(doc_entry)
            ahorros_result.append(ah_entry)

        return {
            "documentos_soporte": documentos_result,
            "ahorros": ahorros_result,
        }

    @staticmethod
    def _pick_value(row: dict, aliases: list[str], fallback: str = "") -> str:
        lowered = {str(k).lower(): v for k, v in row.items()}
        for key in aliases:
            if key in lowered:
                return "" if lowered[key] is None else str(lowered[key])
        return fallback

    @staticmethod
    def _validate_inputs(cedula: str, valor: str) -> None:
        if not cedula.isdigit():
            raise BusinessValidationError("cedula must be numeric")

        try:
            amount = Decimal(valor)
        except InvalidOperation as exc:
            raise BusinessValidationError("valor must be numeric") from exc

        if amount <= 0:
            raise BusinessValidationError("valor must be greater than zero")

    @staticmethod
    def _serialize_item_error(exc: Exception) -> dict[str, str]:
        if isinstance(exc, BusinessValidationError):
            return {"code": exc.code, "message": exc.message}
        if isinstance(exc, UpstreamTimeoutError):
            return {"code": exc.code, "message": exc.message}
        if isinstance(exc, OracleServiceError):
            return {"code": exc.code, "message": exc.message}
        return {"code": "internal_error", "message": "Internal server error"}
