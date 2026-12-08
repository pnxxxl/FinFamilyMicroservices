from django.urls import path

from apps.reports.views import analytics_view


urlpatterns = [
    path("analytics/", analytics_view),
]
