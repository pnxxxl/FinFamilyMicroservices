from rest_framework import status
from rest_framework.test import APITestCase, APIClient

from apps.categories.models import Category
from apps.users.models import FamilyMembership, User
from apps.wallets.models import FamilyWallet, Wallet


class UserAuthAndFamilyAPITests(APITestCase):
    def setUp(self):
        self.client = APIClient()

    def _register(self, email="user@example.com", first_name="Daria", password="Password123"):
        return self.client.post(
            "/api/users/auth/register/",
            {
                "first_name": first_name,
                "email": email,
                "password": password,
                "confirm_password": password,
            },
            format="json",
        )

    def _authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_register_creates_user_tokens_wallets_and_categories(self):
        response = self._register()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("tokens", response.data)
        self.assertIn("access", response.data["tokens"])
        user = User.objects.get(email="user@example.com")
        self.assertEqual(user.first_name, "Daria")
        self.assertEqual(Wallet.objects.filter(owner=user).count(), 3)
        self.assertTrue(Category.objects.filter(owner=user, category_type=Category.TYPE_EXPENSE).exists())
        self.assertTrue(Category.objects.filter(owner=user, category_type=Category.TYPE_INCOME).exists())

    def test_login_returns_tokens_for_existing_user(self):
        self._register(email="login@example.com")

        response = self.client.post(
            "/api/users/auth/login/",
            {"email": "login@example.com", "password": "Password123", "remember_me": True},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data["tokens"])
        self.assertEqual(response.data["profile"]["user"]["email"], "login@example.com")

    def test_create_join_remove_and_leave_family(self):
        admin_response = self._register(email="admin@example.com")
        admin = User.objects.get(email="admin@example.com")
        self._authenticate(admin)

        create_response = self.client.post("/api/users/family/create/", {"name": "Семья"}, format="json")

        self.assertEqual(create_response.status_code, status.HTTP_200_OK)
        family = FamilyMembership.objects.get(user=admin).family
        self.assertEqual(family.name, "Семья")
        self.assertEqual(FamilyMembership.objects.get(user=admin).role, FamilyMembership.ROLE_ADMIN)
        self.assertTrue(FamilyWallet.objects.filter(family=family).exists())

        member_client = APIClient()
        member_client.post(
            "/api/users/auth/register/",
            {
                "first_name": "Member",
                "email": "member@example.com",
                "password": "Password123",
                "confirm_password": "Password123",
            },
            format="json",
        )
        member = User.objects.get(email="member@example.com")
        member_client.force_authenticate(user=member)

        join_response = member_client.post("/api/users/family/join/", {"invite_code": family.invite_code}, format="json")

        self.assertEqual(join_response.status_code, status.HTTP_200_OK)
        membership = FamilyMembership.objects.get(user=member)
        self.assertEqual(membership.family, family)
        self.assertEqual(membership.role, FamilyMembership.ROLE_MEMBER)

        remove_response = self.client.delete(f"/api/users/family/members/{membership.id}/")

        self.assertEqual(remove_response.status_code, status.HTTP_200_OK)
        self.assertFalse(FamilyMembership.objects.filter(user=member).exists())

        leave_response = self.client.post("/api/users/family/leave/", {}, format="json")

        self.assertEqual(leave_response.status_code, status.HTTP_200_OK)
        self.assertFalse(FamilyMembership.objects.filter(user=admin).exists())

    def test_change_password_successfully_updates_user_password(self):
        self._register(email="password@example.com")
        user = User.objects.get(email="password@example.com")
        self._authenticate(user)

        response = self.client.post(
            "/api/users/profile/change-password/",
            {
                "current_password": "Password123",
                "new_password": "NewPassword123",
                "confirm_password": "NewPassword123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.check_password("NewPassword123"))

    def test_change_password_rejects_wrong_current_password(self):
        self._register(email="wrong-password@example.com")
        user = User.objects.get(email="wrong-password@example.com")
        self._authenticate(user)

        response = self.client.post(
            "/api/users/profile/change-password/",
            {
                "current_password": "WrongPassword123",
                "new_password": "NewPassword123",
                "confirm_password": "NewPassword123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        user.refresh_from_db()
        self.assertTrue(user.check_password("Password123"))
