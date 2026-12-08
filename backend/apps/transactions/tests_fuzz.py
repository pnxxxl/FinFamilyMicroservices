from decimal import Decimal
from uuid import uuid4

from hypothesis import HealthCheck, given, settings, strategies as st
from hypothesis.extra.django import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.categories.models import Category
from apps.shared.bootstrap import initialize_user_workspace
from apps.transactions.models import Transaction
from apps.users.models import Family, FamilyMembership, User
from apps.wallets.models import FamilyWallet, Wallet


money = st.decimals(
    min_value=Decimal("0.01"),
    max_value=Decimal("1500.00"),
    places=2,
    allow_nan=False,
    allow_infinity=False,
)

transaction_operations = st.lists(
    st.tuples(
        st.sampled_from([Transaction.TYPE_EXPENSE, Transaction.TYPE_INCOME]),
        st.sampled_from([Wallet.TYPE_CARD, Wallet.TYPE_SAVINGS]),
        money,
        st.booleans(),
    ),
    min_size=1,
    max_size=20,
)


class TransactionWalletFuzzTests(TestCase):
    def _prepare_workspace(self):
        User.objects.filter(username="fuzz-transactions@example.com").delete()
        self.user = User.objects.create_user(
            username="fuzz-transactions@example.com",
            email="fuzz-transactions@example.com",
            first_name="Fuzz",
            password="Password123",
        )
        initialize_user_workspace(self.user)
        self.api_client = APIClient()
        self.api_client.force_authenticate(user=self.user)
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

    def _reset_balances(self):
        Transaction.objects.filter(owner=self.user).delete()
        for wallet_type in [Wallet.TYPE_CARD, Wallet.TYPE_SAVINGS]:
            Wallet.objects.filter(owner=self.user, wallet_type=wallet_type).update(balance=Decimal("1000.00"))

    def _wallet(self, wallet_type):
        return Wallet.objects.get(owner=self.user, wallet_type=wallet_type)

    def _post_transaction(self, transaction_type, wallet_type, amount):
        category = self.income_category if transaction_type == Transaction.TYPE_INCOME else self.expense_category
        return self.api_client.post(
            "/api/transactions/",
            {
                "transaction_type": transaction_type,
                "space_type": Transaction.SPACE_PERSONAL,
                "amount": str(amount),
                "category": category.id,
                "wallet": self._wallet(wallet_type).id,
                "comment": "fuzz",
                "transaction_date": "2026-05-28",
            },
            format="json",
        )

    @settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])
    @given(operations=transaction_operations)
    def test_fuzz_personal_transactions_preserve_wallet_balances(self, operations):
        self._prepare_workspace()
        self._reset_balances()
        expected = {
            Wallet.TYPE_CARD: Decimal("1000.00"),
            Wallet.TYPE_SAVINGS: Decimal("1000.00"),
        }

        for transaction_type, wallet_type, amount, delete_after_create in operations:
            response = self._post_transaction(transaction_type, wallet_type, amount)

            if transaction_type == Transaction.TYPE_EXPENSE and expected[wallet_type] < amount:
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            else:
                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                if transaction_type == Transaction.TYPE_EXPENSE:
                    expected[wallet_type] -= amount
                else:
                    expected[wallet_type] += amount

                if delete_after_create:
                    delete_response = self.api_client.delete(f"/api/transactions/{response.data['id']}/")
                    self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
                    if transaction_type == Transaction.TYPE_EXPENSE:
                        expected[wallet_type] += amount
                    else:
                        expected[wallet_type] -= amount

            wallet = self._wallet(wallet_type)
            self.assertEqual(wallet.balance, expected[wallet_type])
            self.assertGreaterEqual(wallet.balance, Decimal("0.00"))

    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.too_slow])
    @given(
        amount=st.one_of(
            st.none(),
            st.text(min_size=0, max_size=16),
            st.decimals(
                min_value=Decimal("-1000.00"),
                max_value=Decimal("0.00"),
                places=2,
                allow_nan=False,
                allow_infinity=False,
            ).map(str),
            money.map(str),
        ),
        transaction_type=st.one_of(
            st.sampled_from([Transaction.TYPE_EXPENSE, Transaction.TYPE_INCOME, "", "refund"]),
            st.text(min_size=0, max_size=12),
        ),
        include_category=st.booleans(),
        include_wallet=st.booleans(),
    )
    def test_fuzz_transaction_payloads_never_crash_api(
        self,
        amount,
        transaction_type,
        include_category,
        include_wallet,
    ):
        self._prepare_workspace()
        self._reset_balances()
        payload = {
            "transaction_type": transaction_type,
            "space_type": Transaction.SPACE_PERSONAL,
            "amount": amount,
            "comment": "payload fuzz",
            "transaction_date": "2026-05-28",
        }
        if include_category:
            payload["category"] = self.expense_category.id
        if include_wallet:
            payload["wallet"] = self._wallet(Wallet.TYPE_CARD).id

        response = self.api_client.post("/api/transactions/", payload, format="json")

        self.assertLess(response.status_code, 500)

    @settings(max_examples=20, deadline=None, suppress_health_check=[HealthCheck.too_slow])
    @given(amount=money, use_family_wallet=st.booleans())
    def test_fuzz_family_expense_sources_preserve_expected_balance(self, amount, use_family_wallet):
        self._prepare_workspace()
        Transaction.objects.filter(owner=self.user).delete()
        FamilyMembership.objects.filter(user=self.user).delete()
        Family.objects.filter(name__startswith="Fuzz family").delete()

        family = Family.objects.create(name="Fuzz family", invite_code=uuid4().hex[:12].upper())
        FamilyMembership.objects.create(user=self.user, family=family, role=FamilyMembership.ROLE_ADMIN)
        family_wallet = FamilyWallet.objects.create(family=family, balance=Decimal("1000.00"))
        family_category = Category.objects.create(
            family=family,
            name="Fuzz family category",
            category_type=Category.TYPE_EXPENSE,
            space_type=Category.KIND_FAMILY,
        )
        card = self._wallet(Wallet.TYPE_CARD)
        card.balance = Decimal("1000.00")
        card.save(update_fields=["balance"])
        payload = {
            "transaction_type": Transaction.TYPE_EXPENSE,
            "space_type": Transaction.SPACE_FAMILY,
            "amount": str(amount),
            "category": family_category.id,
            "spent_by": self.user.id,
            "use_family_wallet": use_family_wallet,
            "transaction_date": "2026-05-28",
        }
        if not use_family_wallet:
            payload["wallet"] = card.id

        response = self.api_client.post("/api/transactions/", payload, format="json")

        self.assertIn(response.status_code, [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST])
        family_wallet.refresh_from_db()
        card.refresh_from_db()
        if response.status_code == status.HTTP_201_CREATED:
            if use_family_wallet:
                self.assertEqual(family_wallet.balance, Decimal("1000.00") - amount)
                self.assertEqual(card.balance, Decimal("1000.00"))
            else:
                self.assertEqual(card.balance, Decimal("1000.00") - amount)
                self.assertEqual(family_wallet.balance, Decimal("1000.00"))
        else:
            self.assertEqual(family_wallet.balance, Decimal("1000.00"))
            self.assertEqual(card.balance, Decimal("1000.00"))
