import os
import random
import string
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.db.utils import IntegrityError

from apps.categories.models import Category
from apps.goals.models import Goal, GoalContribution
from apps.transactions.models import Transaction
from apps.users.models import Family, FamilyMembership, User
from apps.wallets.models import FamilyWallet, Wallet, WalletTransfer


def _code():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


def _ensure_category(category_map, *, name, category_type, space_type, owner=None, family=None):
    category, _ = Category.objects.get_or_create(
        name=name,
        category_type=category_type,
        space_type=space_type,
        owner=owner,
        family=family,
        defaults={"is_system": True},
    )
    category_map[(name, category_type, space_type)] = category


@transaction.atomic
def ensure_demo_data():
    seed_password = os.environ["FINFAMILY_SEED_PASSWORD"]
    user = User.objects.filter(username="daria").first()
    if user:
        return user

    try:
        user = User.objects.create_user(
            username="daria",
            password=seed_password,
            first_name="Дарья",
            email="daria@example.com",
            photo="https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=300&q=80",
        )
    except IntegrityError:
        return User.objects.get(username="daria")

    if not user.has_usable_password():
        user.set_password(seed_password)
        user.save(update_fields=["password"])

    spouse, _ = User.objects.get_or_create(
        username="ivan",
        defaults={
            "first_name": "Иван",
            "email": "ivan@example.com",
            "photo": "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&w=300&q=80",
        },
    )
    if not spouse.has_usable_password():
        spouse.set_password(seed_password)
        spouse.save(update_fields=["password"])

    family, _ = Family.objects.get_or_create(name="Семья Ивановых", defaults={"invite_code": _code()})
    FamilyMembership.objects.get_or_create(
        family=family,
        user=user,
        defaults={"role": FamilyMembership.ROLE_ADMIN},
    )
    FamilyMembership.objects.get_or_create(
        family=family,
        user=spouse,
        defaults={"role": FamilyMembership.ROLE_MEMBER},
    )
    FamilyWallet.objects.get_or_create(family=family, defaults={"balance": Decimal("45000")})

    category_map = {}
    personal_categories = [
        ("Еда", "expense"),
        ("Транспорт", "expense"),
        ("Коммуналка", "expense"),
        ("Одежда", "expense"),
        ("Развлечения", "expense"),
        ("Здоровье", "expense"),
        ("Связь", "expense"),
        ("Кафе/Рестораны", "expense"),
        ("Прочее", "expense"),
        ("Зарплата", "income"),
        ("Подарок", "income"),
        ("Подработка", "income"),
        ("Кэшбэк", "income"),
        ("Проценты по вкладу", "income"),
        ("Прочее", "income"),
    ]
    family_categories = [
        ("Продукты", "expense"),
        ("Дети", "expense"),
        ("Дом", "expense"),
        ("Отдых", "expense"),
    ]
    for name, category_type in personal_categories:
        _ensure_category(
            category_map,
            name=name,
            category_type=category_type,
            space_type=Category.KIND_PERSONAL,
            owner=user,
        )
    for name, category_type in family_categories:
        _ensure_category(
            category_map,
            name=name,
            category_type=category_type,
            space_type=Category.KIND_FAMILY,
            family=family,
        )

    cash, _ = Wallet.objects.get_or_create(
        owner=user,
        wallet_type=Wallet.TYPE_CASH,
        defaults={"name": "Наличные", "balance": Decimal("12500")},
    )
    card, _ = Wallet.objects.get_or_create(
        owner=user,
        wallet_type=Wallet.TYPE_CARD,
        defaults={"name": "Карта", "balance": Decimal("87400")},
    )
    savings, _ = Wallet.objects.get_or_create(
        owner=user,
        wallet_type=Wallet.TYPE_SAVINGS,
        defaults={"name": "Сберегательный счёт", "balance": Decimal("0")},
    )

    today = date.today()
    if not Transaction.objects.filter(owner=user, space_type=Transaction.SPACE_PERSONAL).exists():
        personal_expenses = [
            ("Еда", "8500"),
            ("Транспорт", "2700"),
            ("Коммуналка", "5100"),
            ("Развлечения", "3200"),
            ("Кафе/Рестораны", "1800"),
            ("Одежда", "7400"),
        ]
        for index, (name, amount) in enumerate(personal_expenses):
            Transaction.objects.create(
                owner=user,
                transaction_type=Transaction.TYPE_EXPENSE,
                space_type=Transaction.SPACE_PERSONAL,
                amount=Decimal(amount),
                category=category_map[(name, "expense", "personal")],
                wallet=card if index % 2 == 0 else cash,
                comment=f"Трата по категории {name.lower()}",
                transaction_date=today - timedelta(days=index * 3),
            )
        personal_income = [("Зарплата", "120000"), ("Подработка", "18000"), ("Кэшбэк", "900")]
        for index, (name, amount) in enumerate(personal_income):
            Transaction.objects.create(
                owner=user,
                transaction_type=Transaction.TYPE_INCOME,
                space_type=Transaction.SPACE_PERSONAL,
                amount=Decimal(amount),
                category=category_map[(name, "income", "personal")],
                wallet=card if index < 2 else savings,
                comment=f"Доход: {name.lower()}",
                transaction_date=today - timedelta(days=5 + index * 9),
            )

    if not Transaction.objects.filter(family=family, space_type=Transaction.SPACE_FAMILY).exists():
        family_expenses = [
            ("Продукты", "9500", user),
            ("Дом", "4300", spouse),
            ("Отдых", "6200", user),
            ("Дети", "5100", spouse),
        ]
        for index, (name, amount, spender) in enumerate(family_expenses):
            Transaction.objects.create(
                owner=user,
                family=family,
                transaction_type=Transaction.TYPE_EXPENSE,
                space_type=Transaction.SPACE_FAMILY,
                amount=Decimal(amount),
                category=category_map[(name, "expense", "family")],
                spent_by=spender,
                comment=f"Семейная трата: {name.lower()}",
                transaction_date=today - timedelta(days=index * 4),
            )

    coffee_goal, _ = Goal.objects.get_or_create(
        owner=user,
        space_type=Goal.SPACE_PERSONAL,
        name="Кофемашина",
        defaults={
            "target_amount": Decimal("30000"),
            "saved_amount": Decimal("18500"),
            "due_date": today + timedelta(days=80),
        },
    )
    trip_goal, _ = Goal.objects.get_or_create(
        family=family,
        space_type=Goal.SPACE_FAMILY,
        name="Поездка на море",
        defaults={
            "target_amount": Decimal("100000"),
            "saved_amount": Decimal("58000"),
            "due_date": today + timedelta(days=160),
        },
    )
    GoalContribution.objects.get_or_create(goal=trip_goal, contributor=user, amount=Decimal("30000"))
    GoalContribution.objects.get_or_create(goal=trip_goal, contributor=spouse, amount=Decimal("28000"))

    WalletTransfer.objects.get_or_create(
        owner=user,
        transfer_type=WalletTransfer.TYPE_DEPOSIT,
        amount=Decimal("15000"),
        source_wallet="Карта",
        destination_wallet="Сберегательный счёт",
    )
    WalletTransfer.objects.get_or_create(
        owner=user,
        transfer_type=WalletTransfer.TYPE_GOAL,
        amount=Decimal("5000"),
        source_wallet="Сберегательный счёт",
        destination_wallet="Цель",
        goal_name=coffee_goal.name,
    )
    WalletTransfer.objects.get_or_create(
        owner=user,
        transfer_type=WalletTransfer.TYPE_FAMILY_DEPOSIT,
        amount=Decimal("7000"),
        source_wallet="Личный сберегательный счёт",
        destination_wallet="Семейный счёт",
    )
    return user
