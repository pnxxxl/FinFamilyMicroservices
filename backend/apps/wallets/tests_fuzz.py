from decimal import Decimal

from hypothesis import HealthCheck, given, settings, strategies as st
from hypothesis.extra.django import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.shared.bootstrap import initialize_user_workspace
from apps.users.models import User
from apps.wallets.models import Wallet, WalletTransfer


money = st.decimals(
    min_value=Decimal("0.01"),
    max_value=Decimal("1500.00"),
    places=2,
    allow_nan=False,
    allow_infinity=False,
)

transfer_operations = st.lists(
    st.tuples(
        st.sampled_from([WalletTransfer.TYPE_DEPOSIT, WalletTransfer.TYPE_WITHDRAW]),
        st.sampled_from([Wallet.TYPE_CARD, Wallet.TYPE_SAVINGS]),
        money,
    ),
    min_size=1,
    max_size=20,
)


class WalletTransferFuzzTests(TestCase):
    def _prepare_workspace(self):
        User.objects.filter(username="fuzz-wallets@example.com").delete()
        self.user = User.objects.create_user(
            username="fuzz-wallets@example.com",
            email="fuzz-wallets@example.com",
            first_name="Fuzz",
            password="Password123",
        )
        initialize_user_workspace(self.user)
        self.api_client = APIClient()
        self.api_client.force_authenticate(user=self.user)

    def _reset_balances(self):
        WalletTransfer.objects.filter(owner=self.user).delete()
        for wallet_type in [Wallet.TYPE_CARD, Wallet.TYPE_SAVINGS]:
            Wallet.objects.filter(owner=self.user, wallet_type=wallet_type).update(balance=Decimal("1000.00"))

    def _wallet(self, wallet_type):
        return Wallet.objects.get(owner=self.user, wallet_type=wallet_type)

    @settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])
    @given(operations=transfer_operations)
    def test_fuzz_wallet_transfers_preserve_balance_invariants(self, operations):
        self._prepare_workspace()
        self._reset_balances()
        expected = {
            Wallet.TYPE_CARD: Decimal("1000.00"),
            Wallet.TYPE_SAVINGS: Decimal("1000.00"),
        }

        for transfer_type, source_type, amount in operations:
            destination_type = Wallet.TYPE_SAVINGS if source_type == Wallet.TYPE_CARD else Wallet.TYPE_CARD
            response = self.api_client.post(
                "/api/wallets/transfer/",
                {
                    "transfer_type": transfer_type,
                    "source_wallet_type": source_type,
                    "destination_wallet_type": destination_type,
                    "amount": str(amount),
                },
                format="json",
            )

            if expected[source_type] < amount:
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            else:
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                expected[source_type] -= amount
                expected[destination_type] += amount

            for wallet_type in [Wallet.TYPE_CARD, Wallet.TYPE_SAVINGS]:
                wallet = self._wallet(wallet_type)
                self.assertEqual(wallet.balance, expected[wallet_type])
                self.assertGreaterEqual(wallet.balance, Decimal("0.00"))

    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.too_slow])
    @given(
        transfer_type=st.one_of(
            st.sampled_from(
                [
                    WalletTransfer.TYPE_DEPOSIT,
                    WalletTransfer.TYPE_WITHDRAW,
                    WalletTransfer.TYPE_GOAL,
                    "",
                    "unknown",
                ]
            ),
            st.text(min_size=0, max_size=20),
        ),
        amount=st.one_of(st.none(), st.text(min_size=0, max_size=16), money.map(str)),
        source_type=st.one_of(st.sampled_from([Wallet.TYPE_CARD, Wallet.TYPE_SAVINGS, "", "crypto"]), st.text(max_size=10)),
        destination_type=st.one_of(st.sampled_from([Wallet.TYPE_CARD, Wallet.TYPE_SAVINGS, "", "crypto"]), st.text(max_size=10)),
    )
    def test_fuzz_transfer_payloads_never_crash_api(
        self,
        transfer_type,
        amount,
        source_type,
        destination_type,
    ):
        self._prepare_workspace()
        self._reset_balances()
        response = self.api_client.post(
            "/api/wallets/transfer/",
            {
                "transfer_type": transfer_type,
                "source_wallet_type": source_type,
                "destination_wallet_type": destination_type,
                "amount": amount,
            },
            format="json",
        )

        self.assertLess(response.status_code, 500)
