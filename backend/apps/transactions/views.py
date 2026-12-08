from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction as db_transaction
from django.db.models import Q, Sum
from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.transactions.models import Transaction
from apps.transactions.serializers import TransactionSerializer
from apps.users.models import FamilyMembership, User
from apps.wallets.models import FamilyWallet, Wallet


def _wallet_delta(transaction):
    if not transaction.wallet_id and not transaction.use_family_wallet:
        return Decimal("0")
    amount = Decimal(str(transaction.amount))
    if transaction.transaction_type == Transaction.TYPE_EXPENSE:
        return -amount
    if transaction.transaction_type == Transaction.TYPE_INCOME:
        return amount
    return Decimal("0")


def _apply_wallet_delta(transaction, *, reverse=False):
    delta = _wallet_delta(transaction)
    if reverse:
        delta = -delta

    if transaction.use_family_wallet and transaction.family_id:
        wallet = FamilyWallet.objects.select_for_update().get(family_id=transaction.family_id)
    elif transaction.wallet_id:
        wallet = Wallet.objects.select_for_update().get(pk=transaction.wallet_id)
    else:
        return

    if isinstance(wallet, Wallet) and wallet.wallet_type == Wallet.TYPE_CASH:
        return

    if delta < 0 and not reverse and wallet.balance < abs(delta):
        raise ValidationError({"wallet": ["Недостаточно средств на выбранном счете."]})
    wallet.balance += delta
    wallet.save(update_fields=["balance"])


def _can_manage_family_transaction(transaction, user):
    return transaction.owner_id == user.id or transaction.spent_by_id == user.id


def _payload_bool(value):
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).lower() in {"1", "true", "yes", "on"}


class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        membership = FamilyMembership.objects.filter(user=user).select_related("family").first()
        family = membership.family if membership else None
        queryset = Transaction.objects.filter(Q(owner=user) | Q(family=family)) if family else Transaction.objects.filter(owner=user)
        transaction_type = self.request.query_params.get("transaction_type")
        space_type = self.request.query_params.get("space_type")
        search = self.request.query_params.get("search")
        if transaction_type:
            queryset = queryset.filter(transaction_type=transaction_type)
        if space_type:
            queryset = queryset.filter(space_type=space_type)
            if space_type == Transaction.SPACE_FAMILY and family:
                queryset = queryset.filter(family=family)
        if search:
            queryset = queryset.filter(Q(comment__icontains=search) | Q(category__name__icontains=search))
        return queryset.select_related("category", "wallet", "spent_by")

    def _save_transaction(self, serializer):
        user = self.request.user
        membership = FamilyMembership.objects.filter(user=user).select_related("family").first()
        family = membership.family if membership else None
        space_type = self.request.data.get("space_type", Transaction.SPACE_PERSONAL)
        use_family_wallet = _payload_bool(self.request.data.get("use_family_wallet", getattr(serializer.instance, "use_family_wallet", False)))
        spent_by = None
        if self.request.data.get("spent_by"):
            spent_by = User.objects.filter(pk=self.request.data.get("spent_by")).first()
        amount = self.request.data.get("amount")
        return serializer.save(
            owner=user,
            family=family if space_type == Transaction.SPACE_FAMILY else None,
            spent_by=spent_by if space_type == Transaction.SPACE_FAMILY else None,
            amount=Decimal(str(amount if amount is not None else serializer.instance.amount)),
            wallet=None if use_family_wallet else serializer.validated_data.get("wallet", getattr(serializer.instance, "wallet", None)),
            use_family_wallet=use_family_wallet if space_type == Transaction.SPACE_FAMILY else False,
        )

    def perform_create(self, serializer):
        with db_transaction.atomic():
            instance = self._save_transaction(serializer)
            _apply_wallet_delta(instance)

    def perform_update(self, serializer):
        with db_transaction.atomic():
            previous = Transaction.objects.select_for_update().get(pk=serializer.instance.pk)
            if previous.space_type == Transaction.SPACE_FAMILY and not _can_manage_family_transaction(previous, self.request.user):
                raise ValidationError({"detail": "Вы не можете изменить расход другого участника."})
            _apply_wallet_delta(previous, reverse=True)
            instance = self._save_transaction(serializer)
            _apply_wallet_delta(instance)

    def perform_destroy(self, instance):
        with db_transaction.atomic():
            instance = Transaction.objects.select_for_update().get(pk=instance.pk)
            if instance.space_type == Transaction.SPACE_FAMILY and not _can_manage_family_transaction(instance, self.request.user):
                raise ValidationError({"detail": "Вы не можете удалить расход другого участника."})
            _apply_wallet_delta(instance, reverse=True)
            instance.delete()


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard_view(request):
    user = request.user
    membership = FamilyMembership.objects.filter(user=user).select_related("family").first()
    family = membership.family if membership else None
    month_offset = int(request.query_params.get("month_offset", "0"))
    today = date.today().replace(day=1)
    current_month = today
    if month_offset:
        month_seed = today.month - 1 + month_offset
        year = today.year + month_seed // 12
        month = month_seed % 12 + 1
        current_month = today.replace(year=year, month=month)
    next_month = (current_month + timedelta(days=32)).replace(day=1)
    month_expenses = Transaction.objects.filter(
        owner=user,
        transaction_type=Transaction.TYPE_EXPENSE,
        space_type=Transaction.SPACE_PERSONAL,
        transaction_date__gte=current_month,
        transaction_date__lt=next_month,
    )
    total = month_expenses.aggregate(total=Sum("amount"))["total"] or 0
    category_breakdown = list(
        month_expenses.values("category__name").annotate(total=Sum("amount")).order_by("-total")[:5]
    )
    family_total = 0
    if family:
        family_total = (
            Transaction.objects.filter(
                family=family,
                transaction_type=Transaction.TYPE_EXPENSE,
                transaction_date__gte=current_month,
                transaction_date__lt=next_month,
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )
    return Response(
        {
            "current_month": current_month,
            "total_expenses": total,
            "top_categories": category_breakdown,
            "family_name": family.name if family else "",
            "family_total": family_total,
        }
    )
