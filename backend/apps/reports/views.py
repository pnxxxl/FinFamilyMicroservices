from collections import defaultdict
from datetime import date, timedelta

from django.db.models import Sum
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.transactions.models import Transaction


def _period_bounds(period):
    today = date.today()
    if period == "week":
        return today - timedelta(days=6), today
    if period == "year":
        return today.replace(month=1, day=1), today
    return today.replace(day=1), today


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def analytics_view(request):
    user = request.user
    period = request.query_params.get("period", "month")
    data_type = request.query_params.get("data_type", "both")
    start_date, end_date = _period_bounds(period)
    queryset = Transaction.objects.filter(owner=user, transaction_date__range=[start_date, end_date], space_type="personal")
    if data_type in {"expense", "income"}:
        queryset = queryset.filter(transaction_type=data_type)

    categories = list(
        queryset.filter(transaction_type="expense")
        .values("category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )

    daily = defaultdict(lambda: {"income": 0, "expense": 0})
    for item in queryset.order_by("transaction_date"):
        bucket = daily[item.transaction_date.isoformat()]
        bucket[item.transaction_type] += float(item.amount)

    detail = []
    for day_key, values in sorted(daily.items()):
        detail.append(
            {
                "period": day_key,
                "income": round(values["income"], 2),
                "expense": round(values["expense"], 2),
                "difference": round(values["income"] - values["expense"], 2),
            }
        )

    expense_sum = sum(row["expense"] for row in detail)
    previous_start = start_date - (end_date - start_date) - timedelta(days=1)
    previous_end = start_date - timedelta(days=1)
    previous_expense = (
        Transaction.objects.filter(
            owner=user,
            space_type="personal",
            transaction_type="expense",
            transaction_date__range=[previous_start, previous_end],
        ).aggregate(total=Sum("amount"))["total"]
        or 0
    )
    change_percent = 0
    if previous_expense:
        change_percent = round(((expense_sum - float(previous_expense)) / float(previous_expense)) * 100, 2)

    return Response(
        {
            "period": period,
            "data_type": data_type,
            "categories": categories,
            "timeline": detail,
            "comparison": change_percent,
        }
    )
