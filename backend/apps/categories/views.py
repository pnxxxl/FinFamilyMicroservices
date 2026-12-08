from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from apps.categories.models import Category
from apps.categories.serializers import CategorySerializer
from apps.users.models import FamilyMembership


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        membership = FamilyMembership.objects.filter(user=user).select_related("family").first()
        family = membership.family if membership else None
        queryset = Category.objects.filter(owner=user)
        if family:
            queryset = queryset | Category.objects.filter(family=family)
        category_type = self.request.query_params.get("category_type")
        space_type = self.request.query_params.get("space_type")
        if category_type:
            queryset = queryset.filter(category_type=category_type)
        if space_type:
            queryset = queryset.filter(space_type=space_type)
        return queryset.distinct().order_by("name")

    def perform_create(self, serializer):
        user = self.request.user
        membership = FamilyMembership.objects.filter(user=user).select_related("family").first()
        space_type = self.request.data.get("space_type", Category.KIND_PERSONAL)
        if space_type == Category.KIND_FAMILY:
            if not membership:
                raise ValidationError({"space_type": ["Сначала создайте семью или вступите в нее."]})
            serializer.save(owner=None, family=membership.family, is_system=False)
            return
        serializer.save(owner=user, family=None, is_system=False)
