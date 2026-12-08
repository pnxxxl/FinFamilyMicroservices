from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase, APIClient

from apps.categories.models import Category
from apps.shared.bootstrap import initialize_user_workspace
from apps.transactions.models import Transaction
from apps.users.models import Family, FamilyMembership, User
from apps.wallets.models import FamilyWallet, Wallet


class TransactionAPITests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="transactions@example.com",
            email="transactions@example.com",
            first_name="Daria",
            password="Password123",
        )
        initialize_user_workspace(self.user)
        self.client.force_authenticate(user=self.user)
        self.card = Wallet.objects.get(owner=self.user, wallet_type=Wallet.TYPE_CARD)
        self.card.balance = Decimal("1000.00")
        self.card.save(update_fields=["balance"])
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

    def _create_transaction(self, amount="100.00", transaction_type=Transaction.TYPE_EXPENSE, category=None):
        return self.client.post(
            "/api/transactions/",
            {
                "transaction_type": transaction_type,
                "space_type": Transaction.SPACE_PERSONAL,
                "amount": amount,
                "category": (category or self.expense_category).id,
                "wallet": self.card.id,
                "comment": "Тестовая операция",
                "transaction_date": "2026-05-28",
            },
            format="json",
        )

    def test_create_expense_recalculates_wallet_balance(self):
        response = self._create_transaction(amount="150.00")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.card.refresh_from_db()
        self.assertEqual(self.card.balance, Decimal("850.00"))
        self.assertTrue(Transaction.objects.filter(owner=self.user, amount=Decimal("150.00")).exists())

    def test_create_income_recalculates_wallet_balance(self):
        response = self._create_transaction(
            amount="250.00",
            transaction_type=Transaction.TYPE_INCOME,
            category=self.income_category,
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.card.refresh_from_db()
        self.assertEqual(self.card.balance, Decimal("1250.00"))

    def test_update_transaction_rolls_back_previous_delta_and_applies_new_amount(self):
        create_response = self._create_transaction(amount="100.00")
        transaction_id = create_response.data["id"]

        response = self.client.patch(f"/api/transactions/{transaction_id}/", {"amount": "300.00"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.card.refresh_from_db()
        self.assertEqual(self.card.balance, Decimal("700.00"))
        self.assertEqual(Transaction.objects.get(pk=transaction_id).amount, Decimal("300.00"))

    def test_delete_transaction_rolls_back_wallet_delta(self):
        create_response = self._create_transaction(amount="200.00")
        transaction_id = create_response.data["id"]
        self.card.refresh_from_db()
        self.assertEqual(self.card.balance, Decimal("800.00"))

        response = self.client.delete(f"/api/transactions/{transaction_id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.card.refresh_from_db()
        self.assertEqual(self.card.balance, Decimal("1000.00"))
        self.assertFalse(Transaction.objects.filter(pk=transaction_id).exists())

    def test_expense_is_rejected_when_wallet_has_not_enough_money(self):
        response = self._create_transaction(amount="1500.00")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.card.refresh_from_db()
        self.assertEqual(self.card.balance, Decimal("1000.00"))

    def test_create_family_expense_from_family_wallet_recalculates_family_balance(self):
        family = Family.objects.create(name="Семья", invite_code="FAMILY1")
        FamilyMembership.objects.create(user=self.user, family=family, role=FamilyMembership.ROLE_ADMIN)
        family_wallet = FamilyWallet.objects.create(family=family, balance=Decimal("500.00"))
        family_category = Category.objects.create(
            family=family,
            name="Продукты",
            category_type=Category.TYPE_EXPENSE,
            space_type=Category.KIND_FAMILY,
        )

        response = self.client.post(
            "/api/transactions/",
            {
                "transaction_type": Transaction.TYPE_EXPENSE,
                "space_type": Transaction.SPACE_FAMILY,
                "amount": "120.00",
                "category": family_category.id,
                "use_family_wallet": True,
                "spent_by": self.user.id,
                "comment": "Семейные продукты",
                "transaction_date": "2026-05-28",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        family_wallet.refresh_from_db()
        self.assertEqual(family_wallet.balance, Decimal("380.00"))
        transaction = Transaction.objects.get(pk=response.data["id"])
        self.assertEqual(transaction.family, family)
        self.assertTrue(transaction.use_family_wallet)

    def test_family_member_cannot_delete_another_member_transaction(self):
        family = Family.objects.create(name="Семья", invite_code="FAMILY2")
        member = User.objects.create_user(
            username="member-transactions@example.com",
            email="member-transactions@example.com",
            first_name="Member",
            password="Password123",
        )
        FamilyMembership.objects.create(user=self.user, family=family, role=FamilyMembership.ROLE_ADMIN)
        FamilyMembership.objects.create(user=member, family=family, role=FamilyMembership.ROLE_MEMBER)
        family_category = Category.objects.create(
            family=family,
            name="Дом",
            category_type=Category.TYPE_EXPENSE,
            space_type=Category.KIND_FAMILY,
        )
        transaction = Transaction.objects.create(
            owner=self.user,
            family=family,
            transaction_type=Transaction.TYPE_EXPENSE,
            space_type=Transaction.SPACE_FAMILY,
            amount=Decimal("75.00"),
            category=family_category,
            use_family_wallet=True,
            spent_by=self.user,
            transaction_date="2026-05-28",
        )
        self.client.force_authenticate(user=member)

        response = self.client.delete(f"/api/transactions/{transaction.id}/")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Transaction.objects.filter(pk=transaction.id).exists())
