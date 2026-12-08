from rest_framework import serializers

from apps.wallets.models import FamilyWallet, Wallet, WalletTransfer


class WalletSerializer(serializers.ModelSerializer):
    wallet_type_display = serializers.CharField(source="get_wallet_type_display", read_only=True)

    class Meta:
        model = Wallet
        fields = ["id", "owner", "name", "wallet_type", "wallet_type_display", "balance"]


class FamilyWalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = FamilyWallet
        fields = "__all__"


class WalletTransferSerializer(serializers.ModelSerializer):
    transfer_type_display = serializers.CharField(source="get_transfer_type_display", read_only=True)

    class Meta:
        model = WalletTransfer
        fields = "__all__"
