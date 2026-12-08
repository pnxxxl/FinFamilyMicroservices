from django.db import models

from apps.users.models import Family, User


class Category(models.Model):
    TYPE_EXPENSE = "expense"
    TYPE_INCOME = "income"
    KIND_PERSONAL = "personal"
    KIND_FAMILY = "family"

    CATEGORY_TYPES = [
        (TYPE_EXPENSE, "Расход"),
        (TYPE_INCOME, "Доход"),
    ]
    SPACE_TYPES = [
        (KIND_PERSONAL, "Личное"),
        (KIND_FAMILY, "Семейное"),
    ]

    name = models.CharField(max_length=100)
    category_type = models.CharField(max_length=20, choices=CATEGORY_TYPES)
    space_type = models.CharField(max_length=20, choices=SPACE_TYPES, default=KIND_PERSONAL)
    is_system = models.BooleanField(default=False)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name="categories")
    family = models.ForeignKey(Family, on_delete=models.CASCADE, null=True, blank=True, related_name="categories")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
