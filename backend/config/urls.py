"""Root URL configuration for the Knowvia web portal and REST API."""

from django.contrib import admin
from django.urls import include, path

# Customize Django Admin branding to match Knowvia.
admin.site.site_header = "Knowvia Database Administration"
admin.site.site_title = "Knowvia Admin"
admin.site.index_title = "Manage Knowvia Platform Records"

urlpatterns = [
    # Standard Django admin console (available at /django-admin/)
    path("django-admin/", admin.site.urls),
    # REST API v1 endpoints consumed by React Native mobile & web clients
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/learning/", include("apps.learning.urls")),
    path("api/v1/student/", include("apps.students.urls")),
    # Knowvia web portal (Home page, Admin Login, Admin Dashboard)
    path("", include("apps.portal.urls")),
]
