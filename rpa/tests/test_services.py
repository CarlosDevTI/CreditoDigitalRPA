from django.test import SimpleTestCase, override_settings

from linix_rpa_backend.exceptions import OracleServiceError, UpstreamTimeoutError
from rpa.repositories.oracle_repository import OracleRepositoryError, OracleRepositoryTimeoutError
from rpa.services.oracle_service import RpaOracleService


class FakeRepository:
    def __init__(self, rows=None, error=None):
        self.rows = rows or []
        self.error = error

    def execute_procedure(self, procedure_name, cedula, valor):
        if self.error:
            raise self.error
        return self.rows


@override_settings(
    ORACLE_PROCEDURE_DOCUMENTOS="SP_DOCUMENTOSOPO",
    ORACLE_PROCEDURE_AHORROS="SP_CTAHORRO",
)
class RpaOracleServiceTest(SimpleTestCase):
    def test_documentos_mapping(self):
        service = RpaOracleService(
            repository=FakeRepository(rows=[{"DS": "108", "K_NUMDOC": "26106000004", "VALOR": "3963000", "CR": "0"}])
        )
        rows = service.get_documentos_soporte("72156512", "3963000")
        self.assertEqual(rows[0]["ds"], "108")
        self.assertEqual(rows[0]["k_numdoc"], "26106000004")

    def test_ahorros_mapping(self):
        service = RpaOracleService(repository=FakeRepository(rows=[{"A_NUMCTA": "106102002715", "DB": "0", "VALOR": "3963000"}]))
        rows = service.get_ahorros("72156512", "3963000")
        self.assertEqual(rows[0]["a_numcta"], "106102002715")
        self.assertEqual(rows[0]["db"], "0")

    def test_repository_error_is_wrapped(self):
        service = RpaOracleService(repository=FakeRepository(error=OracleRepositoryError("ORA-20000", code=20000)))
        with self.assertRaises(OracleServiceError):
            service.get_documentos_soporte("72156512", "3963000")

    def test_timeout_is_wrapped(self):
        service = RpaOracleService(repository=FakeRepository(error=OracleRepositoryTimeoutError("timeout", code=0)))
        with self.assertRaises(UpstreamTimeoutError):
            service.get_ahorros("72156512", "3963000")
