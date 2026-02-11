from django.test import SimpleTestCase

from rpa.api.serializers import CedulaValorInputSerializer, LoteInputSerializer


class CedulaValorInputSerializerTest(SimpleTestCase):
    def test_valid_payload(self):
        serializer = CedulaValorInputSerializer(data={"cedula": "72156512", "valor": "3963000"})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["cedula"], "72156512")
        self.assertEqual(serializer.validated_data["valor"], "3963000")

    def test_invalid_cedula(self):
        serializer = CedulaValorInputSerializer(data={"cedula": "72A", "valor": "1000"})
        self.assertFalse(serializer.is_valid())
        self.assertIn("cedula", serializer.errors)

    def test_invalid_valor(self):
        serializer = CedulaValorInputSerializer(data={"cedula": "72156512", "valor": "0"})
        self.assertFalse(serializer.is_valid())
        self.assertIn("valor", serializer.errors)


class LoteInputSerializerTest(SimpleTestCase):
    def test_lote_requires_items(self):
        serializer = LoteInputSerializer(data={"items": []})
        self.assertFalse(serializer.is_valid())
        self.assertIn("items", serializer.errors)
