from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.users.views import (
    change_password_view,
    create_family_view,
    join_family_view,
    leave_family_view,
    login_view,
    logout_view,
    profile_view,
    register_view,
    remove_member_view,
    update_profile_view,
    validate_view,
)


urlpatterns = [
    path("auth/validate/", validate_view),
    path("auth/login/", login_view),
    path("auth/register/", register_view),
    path("auth/logout/", logout_view),
    path("auth/refresh/", TokenRefreshView.as_view()),
    path("profile/", profile_view),
    path("profile/update/", update_profile_view),
    path("profile/change-password/", change_password_view),
    path("family/create/", create_family_view),
    path("family/join/", join_family_view),
    path("family/leave/", leave_family_view),
    path("family/members/<int:membership_id>/", remove_member_view),
]
