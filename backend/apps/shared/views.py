from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.categories.models import Category
from apps.goals.models import Goal
from apps.goals.serializers import GoalSerializer
from apps.shared.bootstrap import initialize_user_workspace
from apps.transactions.models import Transaction
from apps.transactions.serializers import TransactionSerializer
from apps.users.models import FamilyMembership
from apps.users.serializers import FamilySerializer, UserSerializer
from apps.wallets.models import Wallet, WalletTransfer
from apps.wallets.serializers import FamilyWalletSerializer, WalletSerializer, WalletTransferSerializer


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def bootstrap_view(request):
    user = request.user
    initialize_user_workspace(user)
    membership = FamilyMembership.objects.filter(user=user).select_related("family__wallet").first()
    family = membership.family if membership else None

    profile = {
        "user": UserSerializer(user, context={"request": request}).data,
        "family": FamilySerializer(family, context={"request": request}).data if family else None,
        "role": membership.role if membership else None,
    }
    return Response(
        {
            "profile": profile,
            "wallets": WalletSerializer(Wallet.objects.filter(owner=user), many=True).data,
            "family_wallet": FamilyWalletSerializer(family.wallet).data if family and hasattr(family, "wallet") else None,
            "transfers": WalletTransferSerializer(WalletTransfer.objects.filter(owner=user).order_by("-created_at"), many=True).data,
            "categories": {
                "personal_expense": list(Category.objects.filter(owner=user, category_type="expense", space_type="personal").values()),
                "personal_income": list(Category.objects.filter(owner=user, category_type="income", space_type="personal").values()),
                "family_expense": list(Category.objects.filter(family=family, category_type="expense", space_type="family").values()) if family else [],
            },
            "transactions": {
                "expenses": TransactionSerializer(
                    Transaction.objects.filter(owner=user, transaction_type="expense", space_type="personal").select_related("category", "wallet", "spent_by"),
                    many=True,
                ).data,
                "income": TransactionSerializer(
                    Transaction.objects.filter(owner=user, transaction_type="income", space_type="personal").select_related("category", "wallet", "spent_by"),
                    many=True,
                ).data,
                "family": TransactionSerializer(
                    Transaction.objects.filter(family=family, space_type="family").select_related("category", "wallet", "spent_by"),
                    many=True,
                ).data if family else [],
            },
            "goals": {
                "personal": GoalSerializer(Goal.objects.filter(owner=user, space_type="personal").prefetch_related("contributions"), many=True).data,
                "family": GoalSerializer(Goal.objects.filter(family=family, space_type="family").prefetch_related("contributions"), many=True).data if family else [],
            },
        }
    )
