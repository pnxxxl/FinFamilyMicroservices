from django.db import models

from apps.users.models import Family, User


class Wallet(models.Model):
    TYPE_CASH = "cash"
    TYPE_CARD = "card"
    TYPE_SAVINGS = "savings"
    TYPE_CHOICES = [
        (TYPE_CASH, "Наличные"),
        (TYPE_CARD, "Карта"),
        (TYPE_SAVINGS, "Сберегательный счёт"),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="wallets")
    name = models.CharField(max_length=100)
    wallet_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]


class FamilyWallet(models.Model):
    family = models.OneToOneField(Family, on_delete=models.CASCADE, related_name="wallet")
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)


class WalletTransfer(models.Model):
    TYPE_DEPOSIT = "deposit"
    TYPE_WITHDRAW = "withdraw"
    TYPE_GOAL = "goal"
    TYPE_FAMILY_DEPOSIT = "family_deposit"
    TYPE_FAMILY_WITHDRAW = "family_withdraw"

    TRANSFER_TYPES = [
        (TYPE_DEPOSIT, "Пополнение"),
        (TYPE_WITHDRAW, "Снятие"),
        (TYPE_GOAL, "Перевод на цель"),
        (TYPE_FAMILY_DEPOSIT, "Пополнение семейного счёта"),
        (TYPE_FAMILY_WITHDRAW, "Снятие с семейного счёта"),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="wallet_transfers")
    transfer_type = models.CharField(max_length=30, choices=TRANSFER_TYPES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    source_wallet = models.CharField(max_length=100, blank=True)
    destination_wallet = models.CharField(max_length=100, blank=True)
    goal_name = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
