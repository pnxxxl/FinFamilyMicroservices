from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.transactions.views import TransactionViewSet, dashboard_view


router = DefaultRouter()
router.register("", TransactionViewSet, basename="transaction")
urlpatterns = [
    path("dashboard/", dashboard_view),
] + router.urls
