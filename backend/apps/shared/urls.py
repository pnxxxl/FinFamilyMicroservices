from django.urls import path

from apps.shared.views import bootstrap_view


urlpatterns = [
    path("bootstrap/", bootstrap_view),
]
