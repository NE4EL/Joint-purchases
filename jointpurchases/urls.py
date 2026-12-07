"""Корневая маршрутизация проекта."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include("homepage.urls")),
    path("purchases/", include("purchases.urls")),
    path("participations/", include("participations.urls")),
]

handler404 = "homepage.views.page_not_found"

if settings.DEBUG_TOOLBAR_ENABLED:
    urlpatterns += [path("__debug__/", include("debug_toolbar.urls"))]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL, document_root=settings.MEDIA_ROOT,
    )

handler403 = "homepage.views.permission_denied"
handler500 = "homepage.views.server_error"
