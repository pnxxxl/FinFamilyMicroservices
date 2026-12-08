from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("categories", "0001_initial"),
        ("users", "0001_initial"),
        ("wallets", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Transaction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("transaction_type", models.CharField(choices=[("expense", "Расход"), ("income", "Доход")], max_length=20)),
                ("space_type", models.CharField(choices=[("personal", "Личное"), ("family", "Семейное")], default="personal", max_length=20)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=12)),
                ("comment", models.CharField(blank=True, max_length=255)),
                ("transaction_date", models.DateField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("category", models.ForeignKey(on_delete=models.deletion.PROTECT, related_name="transactions", to="categories.category")),
                ("family", models.ForeignKey(blank=True, null=True, on_delete=models.deletion.CASCADE, related_name="transactions", to="users.family")),
                ("owner", models.ForeignKey(on_delete=models.deletion.CASCADE, related_name="transactions", to="users.user")),
                ("spent_by", models.ForeignKey(blank=True, null=True, on_delete=models.deletion.SET_NULL, related_name="family_spendings", to="users.user")),
                ("wallet", models.ForeignKey(blank=True, null=True, on_delete=models.deletion.SET_NULL, related_name="transactions", to="wallets.wallet")),
            ],
            options={"ordering": ["-transaction_date", "-created_at"]},
        ),
    ]
