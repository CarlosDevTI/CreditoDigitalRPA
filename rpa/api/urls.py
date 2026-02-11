from django.urls import path

from rpa.api.views import AhorrosView, DocumentosSoporteView, LoteView

urlpatterns = [
    path("documentos-soporte/", DocumentosSoporteView.as_view(), name="documentos-soporte"),
    path("ahorros/", AhorrosView.as_view(), name="ahorros"),
    path("lote/", LoteView.as_view(), name="lote"),
]
