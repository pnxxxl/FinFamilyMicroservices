from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("users", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Goal",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("space_type", models.CharField(choices=[("personal", "Личное"), ("family", "Семейное")], default="personal", max_length=20)),
                ("name", models.CharField(max_length=255)),
                ("target_amount", models.DecimalField(decimal_places=2, max_digits=12)),
                ("saved_amount", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("due_date", models.DateField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("family", models.ForeignKey(blank=True, null=True, on_delete=models.deletion.CASCADE, related_name="goals", to="users.family")),
                ("owner", models.ForeignKey(blank=True, null=True, on_delete=models.deletion.CASCADE, related_name="goals", to="users.user")),
            ],
            options={"ordering": ["due_date", "name"]},
        ),
        migrations.CreateModel(
            name="GoalContribution",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("amount", models.DecimalField(decimal_places=2, max_digits=12)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("contributor", models.ForeignKey(on_delete=models.deletion.CASCADE, related_name="goal_contributions", to="users.user")),
                ("goal", models.ForeignKey(on_delete=models.deletion.CASCADE, related_name="contributions", to="goals.goal")),
            ],
        ),
    ]
