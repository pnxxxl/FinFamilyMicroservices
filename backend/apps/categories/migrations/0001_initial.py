from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("users", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Category",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100)),
                ("category_type", models.CharField(choices=[("expense", "Расход"), ("income", "Доход")], max_length=20)),
                ("space_type", models.CharField(choices=[("personal", "Личное"), ("family", "Семейное")], default="personal", max_length=20)),
                ("is_system", models.BooleanField(default=False)),
                ("family", models.ForeignKey(blank=True, null=True, on_delete=models.deletion.CASCADE, related_name="categories", to="users.family")),
                ("owner", models.ForeignKey(blank=True, null=True, on_delete=models.deletion.CASCADE, related_name="categories", to="users.user")),
            ],
            options={"ordering": ["name"]},
        ),
    ]
