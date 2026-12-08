from datetime import date
from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase, APIClient

from apps.categories.models import Category
from apps.shared.bootstrap import initialize_user_workspace
from apps.transactions.models import Transaction
from apps.users.models import User
from apps.wallets.models import Wallet


class ReportsAPITests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="reports@example.com",
            email="reports@example.com",
            first_name="Daria",
            password="Password123",
        )
        initialize_user_workspace(self.user)
        self.client.force_authenticate(user=self.user)
        self.wallet = Wallet.objects.get(owner=self.user, wallet_type=Wallet.TYPE_CARD)
        self.expense_category = Category.objects.filter(
            owner=self.user,
            category_type=Category.TYPE_EXPENSE,
            space_type=Category.KIND_PERSONAL,
        ).first()
        self.income_category = Category.objects.filter(
            owner=self.user,
            category_type=Category.TYPE_INCOME,
            space_type=Category.KIND_PERSONAL,
        ).first()

    def test_analytics_returns_timeline_and_expense_categories(self):
        today = date.today()
        Transaction.objects.create(
            owner=self.user,
            transaction_type=Transaction.TYPE_INCOME,
            space_type=Transaction.SPACE_PERSONAL,
            amount=Decimal("1000.00"),
            category=self.income_category,
            wallet=self.wallet,
            transaction_date=today,
        )
        Transaction.objects.create(
            owner=self.user,
            transaction_type=Transaction.TYPE_EXPENSE,
            space_type=Transaction.SPACE_PERSONAL,
            amount=Decimal("350.00"),
            category=self.expense_category,
            wallet=self.wallet,
            transaction_date=today,
        )

        response = self.client.get("/api/reports/analytics/?period=month&data_type=both")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["period"], "month")
        self.assertEqual(response.data["data_type"], "both")
        self.assertEqual(len(response.data["timeline"]), 1)
        self.assertEqual(response.data["timeline"][0]["income"], 1000.0)
        self.assertEqual(response.data["timeline"][0]["expense"], 350.0)
        self.assertEqual(response.data["timeline"][0]["difference"], 650.0)
        self.assertEqual(response.data["categories"][0]["category__name"], self.expense_category.name)
        self.assertEqual(Decimal(str(response.data["categories"][0]["total"])), Decimal("350.00"))

    def test_analytics_income_filter_excludes_expense_rows(self):
        today = date.today()
        Transaction.objects.create(
            owner=self.user,
            transaction_type=Transaction.TYPE_INCOME,
            space_type=Transaction.SPACE_PERSONAL,
            amount=Decimal("500.00"),
            category=self.income_category,
            wallet=self.wallet,
            transaction_date=today,
        )
        Transaction.objects.create(
            owner=self.user,
            transaction_type=Transaction.TYPE_EXPENSE,
            space_type=Transaction.SPACE_PERSONAL,
            amount=Decimal("200.00"),
            category=self.expense_category,
            wallet=self.wallet,
            transaction_date=today,
        )

        response = self.client.get("/api/reports/analytics/?period=month&data_type=income")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["timeline"][0]["income"], 500.0)
        self.assertEqual(response.data["timeline"][0]["expense"], 0)
        self.assertEqual(response.data["timeline"][0]["difference"], 500.0)
        self.assertEqual(response.data["categories"], [])
