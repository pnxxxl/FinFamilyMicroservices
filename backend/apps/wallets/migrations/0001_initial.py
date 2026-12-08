from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("users", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Wallet",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100)),
                ("wallet_type", models.CharField(choices=[("cash", "Наличные"), ("card", "Карта"), ("savings", "Сберегательный счёт")], max_length=20)),
                ("balance", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("owner", models.ForeignKey(on_delete=models.deletion.CASCADE, related_name="wallets", to="users.user")),
            ],
            options={"ordering": ["id"]},
        ),
        migrations.CreateModel(
            name="FamilyWallet",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("balance", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("family", models.OneToOneField(on_delete=models.deletion.CASCADE, related_name="wallet", to="users.family")),
            ],
        ),
        migrations.CreateModel(
            name="WalletTransfer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("transfer_type", models.CharField(choices=[("deposit", "Пополнение"), ("withdraw", "Снятие"), ("goal", "Перевод на цель"), ("family_deposit", "Пополнение семейного счёта"), ("family_withdraw", "Снятие с семейного счёта")], max_length=30)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=12)),
                ("source_wallet", models.CharField(blank=True, max_length=100)),
                ("destination_wallet", models.CharField(blank=True, max_length=100)),
                ("goal_name", models.CharField(blank=True, max_length=255)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("owner", models.ForeignKey(on_delete=models.deletion.CASCADE, related_name="wallet_transfers", to="users.user")),
            ],
        ),
    ]
