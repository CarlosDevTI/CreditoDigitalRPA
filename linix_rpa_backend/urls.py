from django.urls import include, path
from rest_framework.schemas import get_schema_view

from django.conf import settings

urlpatterns = [
    path("api/rpa/", include("rpa.api.urls")),
]

if settings.ENABLE_ADMIN:
    from django.contrib import admin

    urlpatterns.insert(0, path("admin/", admin.site.urls))

if settings.HAS_SPECTACULAR:
    from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    ]
else:
    urlpatterns += [
        path(
            "api/schema/",
            get_schema_view(title="LINIX RPA Oracle API", version=settings.API_VERSION),
            name="schema",
        ),
    ]
