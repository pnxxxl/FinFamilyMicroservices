from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.goals.views import GoalViewSet, contribute_goal


router = DefaultRouter()
router.register("", GoalViewSet, basename="goal")
urlpatterns = [
    path("<int:pk>/contribute/", contribute_goal),
] + router.urls
