from django.db import models

from apps.categories.models import Category
from apps.users.models import Family, User
from apps.wallets.models import Wallet


class Transaction(models.Model):
    TYPE_EXPENSE = "expense"
    TYPE_INCOME = "income"
    SPACE_PERSONAL = "personal"
    SPACE_FAMILY = "family"

    TRANSACTION_TYPES = [
        (TYPE_EXPENSE, "Расход"),
        (TYPE_INCOME, "Доход"),
    ]
    SPACE_TYPES = [
        (SPACE_PERSONAL, "Личное"),
        (SPACE_FAMILY, "Семейное"),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="transactions")
    family = models.ForeignKey(Family, on_delete=models.CASCADE, null=True, blank=True, related_name="transactions")
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    space_type = models.CharField(max_length=20, choices=SPACE_TYPES, default=SPACE_PERSONAL)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="transactions")
    wallet = models.ForeignKey(Wallet, on_delete=models.SET_NULL, null=True, blank=True, related_name="transactions")
    use_family_wallet = models.BooleanField(default=False)
    spent_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="family_spendings")
    comment = models.CharField(max_length=255, blank=True)
    transaction_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-transaction_date", "-created_at"]
