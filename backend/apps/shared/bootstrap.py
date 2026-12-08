from apps.categories.models import Category
from apps.users.models import Family
from apps.wallets.models import FamilyWallet, Wallet


PERSONAL_EXPENSE_CATEGORIES = [
    "Еда",
    "Транспорт",
    "Коммуналка",
    "Одежда",
    "Развлечения",
    "Здоровье",
    "Связь",
    "Кафе/Рестораны",
    "Прочее",
]

PERSONAL_INCOME_CATEGORIES = [
    "Зарплата",
    "Подарок",
    "Подработка",
    "Кэшбэк",
    "Проценты по вкладу",
    "Прочее",
]

FAMILY_EXPENSE_CATEGORIES = [
    "Продукты",
    "Дети",
    "Дом",
    "Отдых",
]


def initialize_user_workspace(user):
    starter_balances = {
        Wallet.TYPE_CASH: 0,
        Wallet.TYPE_CARD: 0,
        Wallet.TYPE_SAVINGS: 0,
    }
    for name, wallet_type, balance in [
        ("Наличные", Wallet.TYPE_CASH, 0),
        ("Карта", Wallet.TYPE_CARD, 0),
        ("Сберегательный счёт", Wallet.TYPE_SAVINGS, 0),
    ]:
        Wallet.objects.get_or_create(
            owner=user,
            wallet_type=wallet_type,
            defaults={"name": name, "balance": balance},
        )

    Wallet.objects.filter(owner=user, wallet_type=Wallet.TYPE_CASH).update(balance=0)

    wallets = list(Wallet.objects.filter(owner=user))
    if wallets and all(wallet.balance == 0 for wallet in wallets):
        for wallet in wallets:
            wallet.balance = starter_balances.get(wallet.wallet_type, 0)
            wallet.save(update_fields=["balance"])

    for name in PERSONAL_EXPENSE_CATEGORIES:
        Category.objects.get_or_create(
            owner=user,
            name=name,
            category_type=Category.TYPE_EXPENSE,
            space_type=Category.KIND_PERSONAL,
            defaults={"is_system": True},
        )

    for name in PERSONAL_INCOME_CATEGORIES:
        Category.objects.get_or_create(
            owner=user,
            name=name,
            category_type=Category.TYPE_INCOME,
            space_type=Category.KIND_PERSONAL,
            defaults={"is_system": True},
        )


def initialize_family_workspace(family: Family):
    FamilyWallet.objects.get_or_create(family=family, defaults={"balance": 0})
    for name in FAMILY_EXPENSE_CATEGORIES:
        Category.objects.get_or_create(
            family=family,
            name=name,
            category_type=Category.TYPE_EXPENSE,
            space_type=Category.KIND_FAMILY,
            defaults={"is_system": True},
        )
