from rest_framework import serializers

from apps.transactions.models import Transaction


class TransactionSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    wallet_name = serializers.CharField(source="wallet.name", read_only=True)
    spent_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            "id",
            "owner",
            "family",
            "transaction_type",
            "space_type",
            "amount",
            "category",
            "category_name",
            "wallet",
            "wallet_name",
            "use_family_wallet",
            "spent_by",
            "spent_by_name",
            "comment",
            "transaction_date",
            "created_at",
        ]
        read_only_fields = ["owner", "family", "category_name", "wallet_name", "spent_by_name", "created_at"]

    def get_spent_by_name(self, obj):
        return str(obj.spent_by) if obj.spent_by else ""

    def validate(self, attrs):
        amount = attrs.get("amount", getattr(self.instance, "amount", None))
        category = attrs.get("category", getattr(self.instance, "category", None))
        wallet = attrs.get("wallet", getattr(self.instance, "wallet", None))
        space_type = attrs.get("space_type", getattr(self.instance, "space_type", "personal"))
        use_family_wallet = attrs.get("use_family_wallet", getattr(self.instance, "use_family_wallet", False))
        if amount is None or amount <= 0:
            raise serializers.ValidationError({"amount": ["Введите сумму больше нуля."]})
        if not category:
            raise serializers.ValidationError({"category": ["Выберите категорию."]})
        if space_type == "personal" and not wallet:
            raise serializers.ValidationError({"wallet": ["Выберите счет или карту."]})
        if space_type == "family" and not wallet and not use_family_wallet:
            raise serializers.ValidationError({"wallet": ["Выберите, откуда списать деньги."]})
        return attrs
