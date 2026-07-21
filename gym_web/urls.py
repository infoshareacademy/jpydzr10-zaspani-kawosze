"""
URL configuration for gym_web project.
"""

from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth.forms import AuthenticationForm
from django.urls import include, path
from django.utils.translation import gettext_lazy as _

from members.views import admin_login_or_register


admin.site.login_form = AuthenticationForm
admin.site.site_header = _("Administracja Django")
admin.site.site_title = _("Administracja Django")
admin.site.index_title = _("Panel administratora")

urlpatterns = [
    path("i18n/", include("django.conf.urls.i18n")),
]

urlpatterns += i18n_patterns(
    path("admin/login/", admin_login_or_register, name="admin_login"),
    path("admin/", admin.site.urls),
    path("", include("members.urls")),
    prefix_default_language=False,
)

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / "static")
