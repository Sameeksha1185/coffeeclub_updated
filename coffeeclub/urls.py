from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Coffee Club Administration"
admin.site.site_title = "Coffee Club Admin"
admin.site.index_title = "Manage Coffee Club"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("cafe.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
