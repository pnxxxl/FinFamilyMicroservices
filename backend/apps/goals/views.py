from decimal import Decimal

from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.goals.models import Goal, GoalContribution
from apps.goals.serializers import GoalSerializer
from apps.users.models import FamilyMembership


class GoalViewSet(viewsets.ModelViewSet):
    serializer_class = GoalSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        membership = FamilyMembership.objects.filter(user=user).select_related("family").first()
        family = membership.family if membership else None
        queryset = Goal.objects.filter(owner=user) | Goal.objects.filter(family=family) if family else Goal.objects.filter(owner=user)
        space_type = self.request.query_params.get("space_type")
        if space_type:
            queryset = queryset.filter(space_type=space_type)
        return queryset.distinct().prefetch_related("contributions")

    def perform_create(self, serializer):
        user = self.request.user
        membership = FamilyMembership.objects.filter(user=user).select_related("family").first()
        family = membership.family if membership else None
        space_type = self.request.data.get("space_type", Goal.SPACE_PERSONAL)
        serializer.save(owner=user if space_type == Goal.SPACE_PERSONAL else None, family=family if space_type == Goal.SPACE_FAMILY else None)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def contribute_goal(request, pk):
    user = request.user
    goal = Goal.objects.get(pk=pk)
    amount = Decimal(str(request.data.get("amount", "0")))
    if amount <= 0:
        raise ValidationError("Amount must be positive.")
    goal.saved_amount += amount
    goal.save(update_fields=["saved_amount"])
    GoalContribution.objects.create(goal=goal, contributor=user, amount=amount)
    return Response({"status": "ok"})
