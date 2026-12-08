from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/issues/", include("issues.api_urls")),
    path("", include("issues.urls")),
]
