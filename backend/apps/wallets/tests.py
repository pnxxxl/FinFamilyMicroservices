from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase, APIClient

from apps.shared.bootstrap import initialize_user_workspace
from apps.users.models import FamilyMembership, User
from apps.wallets.models import FamilyWallet, Wallet, WalletTransfer


class WalletTransferAPITests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="wallets@example.com",
            email="wallets@example.com",
            first_name="Daria",
            password="Password123",
        )
        initialize_user_workspace(self.user)
        self.client.force_authenticate(user=self.user)
        self.card = Wallet.objects.get(owner=self.user, wallet_type=Wallet.TYPE_CARD)
        self.savings = Wallet.objects.get(owner=self.user, wallet_type=Wallet.TYPE_SAVINGS)
        self.card.balance = Decimal("500.00")
        self.savings.balance = Decimal("1000.00")
        self.card.save(update_fields=["balance"])
        self.savings.save(update_fields=["balance"])

    def test_transfer_from_cash_to_savings_increases_destination_without_decreasing_cash(self):
        cash = Wallet.objects.get(owner=self.user, wallet_type=Wallet.TYPE_CASH)

        response = self.client.post(
            "/api/wallets/transfer/",
            {
                "transfer_type": WalletTransfer.TYPE_DEPOSIT,
                "source_wallet_type": Wallet.TYPE_CASH,
                "destination_wallet_type": Wallet.TYPE_SAVINGS,
                "amount": "300.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cash.refresh_from_db()
        self.savings.refresh_from_db()
        self.assertEqual(cash.balance, Decimal("0.00"))
        self.assertEqual(self.savings.balance, Decimal("1300.00"))
        self.assertTrue(WalletTransfer.objects.filter(owner=self.user, transfer_type=WalletTransfer.TYPE_DEPOSIT).exists())

    def test_transfer_from_savings_to_card_recalculates_both_balances(self):
        response = self.client.post(
            "/api/wallets/transfer/",
            {
                "transfer_type": WalletTransfer.TYPE_WITHDRAW,
                "source_wallet_type": Wallet.TYPE_SAVINGS,
                "destination_wallet_type": Wallet.TYPE_CARD,
                "amount": "250.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.savings.refresh_from_db()
        self.card.refresh_from_db()
        self.assertEqual(self.savings.balance, Decimal("750.00"))
        self.assertEqual(self.card.balance, Decimal("750.00"))

    def test_family_deposit_and_withdraw_recalculate_family_wallet(self):
        create_response = self.client.post("/api/users/family/create/", {"name": "Семья"}, format="json")
        self.assertEqual(create_response.status_code, status.HTTP_200_OK)
        family = FamilyMembership.objects.get(user=self.user).family
        family_wallet = FamilyWallet.objects.get(family=family)

        deposit_response = self.client.post(
            "/api/wallets/transfer/",
            {
                "transfer_type": WalletTransfer.TYPE_FAMILY_DEPOSIT,
                "source_wallet_type": Wallet.TYPE_SAVINGS,
                "amount": "400.00",
            },
            format="json",
        )

        self.assertEqual(deposit_response.status_code, status.HTTP_200_OK)
        self.savings.refresh_from_db()
        family_wallet.refresh_from_db()
        self.assertEqual(self.savings.balance, Decimal("600.00"))
        self.assertEqual(family_wallet.balance, Decimal("400.00"))

        withdraw_response = self.client.post(
            "/api/wallets/transfer/",
            {
                "transfer_type": WalletTransfer.TYPE_FAMILY_WITHDRAW,
                "destination_wallet_type": Wallet.TYPE_CARD,
                "amount": "150.00",
            },
            format="json",
        )

        self.assertEqual(withdraw_response.status_code, status.HTTP_200_OK)
        family_wallet.refresh_from_db()
        self.card.refresh_from_db()
        self.assertEqual(family_wallet.balance, Decimal("250.00"))
        self.assertEqual(self.card.balance, Decimal("650.00"))

    def test_transfer_is_rejected_when_source_has_not_enough_money(self):
        response = self.client.post(
            "/api/wallets/transfer/",
            {
                "transfer_type": WalletTransfer.TYPE_WITHDRAW,
                "source_wallet_type": Wallet.TYPE_SAVINGS,
                "destination_wallet_type": Wallet.TYPE_CARD,
                "amount": "1500.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.savings.refresh_from_db()
        self.card.refresh_from_db()
        self.assertEqual(self.savings.balance, Decimal("1000.00"))
        self.assertEqual(self.card.balance, Decimal("500.00"))
