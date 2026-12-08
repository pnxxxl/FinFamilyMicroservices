from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase, APIClient

from apps.goals.models import Goal, GoalContribution
from apps.shared.bootstrap import initialize_user_workspace
from apps.users.models import User


class GoalAPITests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="goals@example.com",
            email="goals@example.com",
            first_name="Daria",
            password="Password123",
        )
        initialize_user_workspace(self.user)
        self.client.force_authenticate(user=self.user)

    def test_create_personal_goal(self):
        response = self.client.post(
            "/api/goals/",
            {
                "space_type": Goal.SPACE_PERSONAL,
                "name": "Отпуск",
                "target_amount": "100000.00",
                "due_date": "2026-12-31",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        goal = Goal.objects.get(name="Отпуск")
        self.assertEqual(goal.owner, self.user)
        self.assertIsNone(goal.family)
        self.assertEqual(goal.saved_amount, Decimal("0.00"))
        self.assertEqual(response.data["progress"], 0)

    def test_contribute_goal_increases_saved_amount_and_creates_contribution(self):
        goal = Goal.objects.create(
            owner=self.user,
            space_type=Goal.SPACE_PERSONAL,
            name="Ноутбук",
            target_amount=Decimal("120000.00"),
        )

        response = self.client.post(f"/api/goals/{goal.id}/contribute/", {"amount": "5000.00"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        goal.refresh_from_db()
        self.assertEqual(goal.saved_amount, Decimal("5000.00"))
        contribution = GoalContribution.objects.get(goal=goal)
        self.assertEqual(contribution.contributor, self.user)
        self.assertEqual(contribution.amount, Decimal("5000.00"))

    def test_contribute_goal_rejects_zero_amount(self):
        goal = Goal.objects.create(
            owner=self.user,
            space_type=Goal.SPACE_PERSONAL,
            name="Телефон",
            target_amount=Decimal("80000.00"),
        )

        response = self.client.post(f"/api/goals/{goal.id}/contribute/", {"amount": "0"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        goal.refresh_from_db()
        self.assertEqual(goal.saved_amount, Decimal("0.00"))
        self.assertFalse(GoalContribution.objects.filter(goal=goal).exists())
