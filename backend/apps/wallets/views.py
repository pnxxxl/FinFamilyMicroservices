from decimal import Decimal, InvalidOperation

from django.db import transaction
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.users.models import FamilyMembership
from apps.wallets.models import FamilyWallet, Wallet, WalletTransfer
from apps.wallets.serializers import FamilyWalletSerializer, WalletSerializer, WalletTransferSerializer


def _amount_from_payload(payload, key="amount"):
    try:
        amount = Decimal(str(payload.get(key, "0")))
    except (InvalidOperation, ValueError):
        raise ValidationError({"detail": "Введите сумму числом."})
    if amount <= 0:
        raise ValidationError({"detail": "Введите сумму больше нуля."})
    return amount


def _wallet_for_update(user, wallet_type, field_name):
    try:
        return Wallet.objects.select_for_update().get(owner=user, wallet_type=wallet_type)
    except (Wallet.DoesNotExist, ValueError, TypeError):
        raise ValidationError({field_name: ["Select an existing wallet."]})


def _goal_for_update(goal_id):
    from apps.goals.models import Goal

    try:
        return Goal.objects.select_for_update().get(pk=goal_id)
    except (Goal.DoesNotExist, ValueError, TypeError):
        raise ValidationError({"goal_id": ["Select an existing goal."]})



@api_view(["GET"])
@permission_classes([IsAuthenticated])
def wallet_overview(request):
    user = request.user
    membership = FamilyMembership.objects.filter(user=user).select_related("family__wallet").first()
    family_wallet = membership.family.wallet if membership and hasattr(membership.family, "wallet") else None
    return Response(
        {
            "wallets": WalletSerializer(Wallet.objects.filter(owner=user), many=True).data,
            "family_wallet": FamilyWalletSerializer(family_wallet).data if family_wallet else None,
            "history": WalletTransferSerializer(WalletTransfer.objects.filter(owner=user).order_by("-created_at"), many=True).data,
        }
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def set_card_balance(request):
    try:
        amount = Decimal(str(request.data.get("balance", "0")))
    except (InvalidOperation, ValueError):
        raise ValidationError({"balance": ["Введите баланс карты числом."]})
    if amount < 0:
        raise ValidationError({"balance": ["Введите баланс карты: число не меньше нуля."]})
    wallet = Wallet.objects.get(owner=request.user, wallet_type=Wallet.TYPE_CARD)
    wallet.balance = amount
    wallet.save(update_fields=["balance"])
    return Response({"status": "ok", "wallet": WalletSerializer(wallet).data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def transfer_action(request):
    user = request.user
    payload = request.data
    transfer_type = payload.get("transfer_type", WalletTransfer.TYPE_DEPOSIT)
    amount = _amount_from_payload(payload)

    membership = FamilyMembership.objects.filter(user=user).select_related("family__wallet").first()
    family = membership.family if membership else None

    source_type = payload.get("source_wallet_type")
    destination_type = payload.get("destination_wallet_type")
    goal_id = payload.get("goal_id")

    with transaction.atomic():
        if transfer_type in {WalletTransfer.TYPE_DEPOSIT, WalletTransfer.TYPE_WITHDRAW}:
            source = _wallet_for_update(user, source_type, "source_wallet_type")
            destination = _wallet_for_update(user, destination_type, "destination_wallet_type")
            if source.wallet_type != Wallet.TYPE_CASH and source.balance < amount:
                raise ValidationError({"detail": "Недостаточно средств на выбранном счете."})
            if source.wallet_type != Wallet.TYPE_CASH:
                source.balance -= amount
            destination.balance += amount
            if source.wallet_type != Wallet.TYPE_CASH:
                source.save(update_fields=["balance"])
            destination.save(update_fields=["balance"])
        elif transfer_type == WalletTransfer.TYPE_FAMILY_DEPOSIT:
            if not family:
                raise ValidationError({"detail": "Сначала создайте семью или вступите в нее."})
            source = _wallet_for_update(user, source_type or Wallet.TYPE_SAVINGS, "source_wallet_type")
            destination, _ = FamilyWallet.objects.select_for_update().get_or_create(family=family)
            if source.wallet_type != Wallet.TYPE_CASH and source.balance < amount:
                raise ValidationError({"detail": "Недостаточно средств на выбранном счете."})
            if source.wallet_type != Wallet.TYPE_CASH:
                source.balance -= amount
            destination.balance += amount
            if source.wallet_type != Wallet.TYPE_CASH:
                source.save(update_fields=["balance"])
            destination.save(update_fields=["balance"])
        elif transfer_type == WalletTransfer.TYPE_FAMILY_WITHDRAW:
            if not family:
                raise ValidationError({"detail": "Сначала создайте семью или вступите в нее."})
            source, _ = FamilyWallet.objects.select_for_update().get_or_create(family=family)
            destination = _wallet_for_update(user, destination_type or Wallet.TYPE_CARD, "destination_wallet_type")
            if source.balance < amount:
                raise ValidationError({"detail": "На семейном счете недостаточно средств."})
            source.balance -= amount
            destination.balance += amount
            source.save(update_fields=["balance"])
            destination.save(update_fields=["balance"])
        elif transfer_type == WalletTransfer.TYPE_GOAL:
            source = Wallet.objects.select_for_update().get(owner=user, wallet_type=Wallet.TYPE_SAVINGS)
            goal = _goal_for_update(goal_id)
            if source.balance < amount:
                raise ValidationError({"detail": "Недостаточно средств на сберегательном счете."})
            source.balance -= amount
            goal.saved_amount += amount
            source.save(update_fields=["balance"])
            goal.save(update_fields=["saved_amount"])
        else:
            raise ValidationError({"detail": "Неизвестный тип операции."})

        WalletTransfer.objects.create(
            owner=user,
            transfer_type=transfer_type,
            amount=amount,
            source_wallet=payload.get("source_wallet", ""),
            destination_wallet=payload.get("destination_wallet", ""),
            goal_name=payload.get("goal_name", ""),
        )
    return Response({"status": "ok"})
