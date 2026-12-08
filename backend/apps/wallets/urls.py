from django.urls import path

from apps.wallets.views import set_card_balance, transfer_action, wallet_overview


urlpatterns = [
    path("overview/", wallet_overview),
    path("card-balance/", set_card_balance),
    path("transfer/", transfer_action),
]
