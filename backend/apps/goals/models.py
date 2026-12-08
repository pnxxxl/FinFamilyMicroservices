from django.db import models

from apps.users.models import Family, User


class Goal(models.Model):
    SPACE_PERSONAL = "personal"
    SPACE_FAMILY = "family"
    SPACE_CHOICES = [
        (SPACE_PERSONAL, "Личное"),
        (SPACE_FAMILY, "Семейное"),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name="goals")
    family = models.ForeignKey(Family, on_delete=models.CASCADE, null=True, blank=True, related_name="goals")
    space_type = models.CharField(max_length=20, choices=SPACE_CHOICES, default=SPACE_PERSONAL)
    name = models.CharField(max_length=255)
    target_amount = models.DecimalField(max_digits=12, decimal_places=2)
    saved_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_date", "name"]


class GoalContribution(models.Model):
    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name="contributions")
    contributor = models.ForeignKey(User, on_delete=models.CASCADE, related_name="goal_contributions")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
