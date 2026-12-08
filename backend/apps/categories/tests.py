from rest_framework import status
from rest_framework.test import APITestCase, APIClient

from apps.categories.models import Category
from apps.shared.bootstrap import initialize_user_workspace
from apps.users.models import Family, FamilyMembership, User


class CategoryAPITests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="categories@example.com",
            email="categories@example.com",
            first_name="Daria",
            password="Password123",
        )
        initialize_user_workspace(self.user)
        self.client.force_authenticate(user=self.user)

    def test_create_personal_expense_category(self):
        response = self.client.post(
            "/api/categories/",
            {
                "name": "Книги",
                "category_type": Category.TYPE_EXPENSE,
                "space_type": Category.KIND_PERSONAL,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        category = Category.objects.get(name="Книги")
        self.assertEqual(category.owner, self.user)
        self.assertIsNone(category.family)
        self.assertFalse(category.is_system)

    def test_create_family_category_requires_family_membership(self):
        response = self.client.post(
            "/api/categories/",
            {
                "name": "Дом",
                "category_type": Category.TYPE_EXPENSE,
                "space_type": Category.KIND_FAMILY,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Category.objects.filter(name="Дом", space_type=Category.KIND_FAMILY).exists())

    def test_create_family_category_for_family_member(self):
        family = Family.objects.create(name="Семья", invite_code="CAT123")
        FamilyMembership.objects.create(user=self.user, family=family, role=FamilyMembership.ROLE_ADMIN)

        response = self.client.post(
            "/api/categories/",
            {
                "name": "Дети",
                "category_type": Category.TYPE_EXPENSE,
                "space_type": Category.KIND_FAMILY,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        category = Category.objects.get(name="Дети")
        self.assertEqual(category.family, family)
        self.assertIsNone(category.owner)
        self.assertFalse(category.is_system)
