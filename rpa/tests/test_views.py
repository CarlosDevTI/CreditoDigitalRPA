from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APISimpleTestCase

from linix_rpa_backend.exceptions import OracleServiceError


class FakeService:
    def get_documentos_soporte(self, cedula, valor):
        return [{"ds": "108", "k_numdoc": "26106000004", "valor": valor, "cr": "0"}]

    def get_ahorros(self, cedula, valor):
        return [{"a_numcta": "106102002715", "db": "0", "valor": valor}]

    def get_lote(self, items):
        return {
            "documentos_soporte": [{"cedula": i["cedula"], "valor": i["valor"], "rows": [], "error": None} for i in items],
            "ahorros": [{"cedula": i["cedula"], "valor": i["valor"], "rows": [], "error": None} for i in items],
        }


class ErrorService(FakeService):
    def get_documentos_soporte(self, cedula, valor):
        raise OracleServiceError("oracle failed", details={"ora_code": 20001})


@override_settings(API_BEARER_TOKENS=["test-token"])
class RpaViewsTest(APISimpleTestCase):
    def setUp(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer test-token")

    def test_requires_auth(self):
        self.client.credentials()
        response = self.client.post(reverse("documentos-soporte"), {"cedula": "72156512", "valor": "3963000"}, format="json")
        self.assertEqual(response.status_code, 401)
        self.assertIn("error", response.data)

    @patch("rpa.api.views.get_rpa_service", return_value=FakeService())
    def test_documentos_success(self, _service):
        response = self.client.post(reverse("documentos-soporte"), {"cedula": "72156512", "valor": "3963000"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertIn("meta", response.data)
        self.assertEqual(response.data["rows"][0]["k_numdoc"], "26106000004")

    @patch("rpa.api.views.get_rpa_service", return_value=FakeService())
    def test_ahorros_success(self, _service):
        response = self.client.post(reverse("ahorros"), {"cedula": "72156512", "valor": "3963000"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["rows"][0]["a_numcta"], "106102002715")

    @patch("rpa.api.views.get_rpa_service", return_value=FakeService())
    def test_lote_success(self, _service):
        payload = {
            "items": [
                {"cedula": "72156512", "valor": "3963000"},
                {"cedula": "40411313", "valor": "10000000"},
            ]
        }
        response = self.client.post(reverse("lote"), payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["documentos_soporte"]), 2)

    @patch("rpa.api.views.get_rpa_service", return_value=ErrorService())
    def test_documentos_oracle_error(self, _service):
        response = self.client.post(reverse("documentos-soporte"), {"cedula": "72156512", "valor": "3963000"}, format="json")
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.data["error"]["code"], "oracle_error")
