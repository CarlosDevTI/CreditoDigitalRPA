from decimal import Decimal, InvalidOperation

from rest_framework import serializers


class CedulaValorInputSerializer(serializers.Serializer):
    cedula = serializers.CharField(min_length=5, max_length=20)
    valor = serializers.CharField(max_length=32)

    def validate_cedula(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned.isdigit():
            raise serializers.ValidationError("cedula must contain only digits")
        return cleaned

    def validate_valor(self, value: str) -> str:
        cleaned = value.strip()
        try:
            amount = Decimal(cleaned)
        except InvalidOperation as exc:
            raise serializers.ValidationError("valor must be numeric") from exc
        if amount <= 0:
            raise serializers.ValidationError("valor must be greater than zero")
        return format(amount.normalize(), "f") if amount % 1 else str(amount.quantize(Decimal("1")))


class LoteInputSerializer(serializers.Serializer):
    items = CedulaValorInputSerializer(many=True, allow_empty=False)


class MetaSerializer(serializers.Serializer):
    api_version = serializers.CharField()
    request_id = serializers.CharField()
    duration_ms = serializers.IntegerField()


class DocumentosSoporteRowSerializer(serializers.Serializer):
    ds = serializers.CharField()
    k_numdoc = serializers.CharField()
    valor = serializers.CharField()
    cr = serializers.CharField()


class AhorrosRowSerializer(serializers.Serializer):
    a_numcta = serializers.CharField()
    db = serializers.CharField()
    valor = serializers.CharField()


class DocumentosSoporteResponseSerializer(serializers.Serializer):
    meta = MetaSerializer()
    rows = DocumentosSoporteRowSerializer(many=True)


class AhorrosResponseSerializer(serializers.Serializer):
    meta = MetaSerializer()
    rows = AhorrosRowSerializer(many=True)


class BatchErrorSerializer(serializers.Serializer):
    code = serializers.CharField()
    message = serializers.CharField()


class BatchDocumentosItemSerializer(serializers.Serializer):
    cedula = serializers.CharField()
    valor = serializers.CharField()
    rows = DocumentosSoporteRowSerializer(many=True)
    error = BatchErrorSerializer(allow_null=True)


class BatchAhorrosItemSerializer(serializers.Serializer):
    cedula = serializers.CharField()
    valor = serializers.CharField()
    rows = AhorrosRowSerializer(many=True)
    error = BatchErrorSerializer(allow_null=True)


class LoteResponseSerializer(serializers.Serializer):
    meta = MetaSerializer()
    documentos_soporte = BatchDocumentosItemSerializer(many=True)
    ahorros = BatchAhorrosItemSerializer(many=True)
