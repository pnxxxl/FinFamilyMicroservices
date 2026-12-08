from rest_framework import serializers

from apps.users.models import Family, FamilyMembership, User


class UserSerializer(serializers.ModelSerializer):
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "photo", "photo_url"]

    def get_photo_url(self, obj):
        if not obj.photo:
            return ""
        request = self.context.get("request")
        url = obj.photo.url
        return request.build_absolute_uri(url) if request else url


class FamilyMembershipSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = FamilyMembership
        fields = ["id", "user", "role", "role_display", "joined_at"]


class FamilySerializer(serializers.ModelSerializer):
    memberships = FamilyMembershipSerializer(many=True, read_only=True)

    class Meta:
        model = Family
        fields = ["id", "name", "invite_code", "memberships"]


class RegisterSerializer(serializers.Serializer):
    first_name = serializers.CharField(min_length=2)
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8)
    confirm_password = serializers.CharField(min_length=8)

    def validate_password(self, value):
        try:
            value.encode("ascii")
        except UnicodeEncodeError:
            raise serializers.ValidationError("Пароль должен быть на английском: используйте латинские буквы, цифры и символы.")
        if any(char.isspace() for char in value):
            raise serializers.ValidationError("Пароль не должен содержать пробелы.")
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()
    remember_me = serializers.BooleanField(required=False, default=False)
