from rest_framework import serializers

from apps.categories.models import Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"
        read_only_fields = ["owner", "family", "is_system"]

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Введите название категории.")
        return value
