import random
import string

from django.contrib.auth.hashers import make_password
from django.db import transaction
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from apps.shared.bootstrap import initialize_family_workspace, initialize_user_workspace
from apps.users.models import Family, FamilyMembership, User
from apps.users.serializers import FamilySerializer, LoginSerializer, RegisterSerializer, UserSerializer


def _validate_english_password(password):
    try:
        password.encode("ascii")
    except UnicodeEncodeError:
        raise ValidationError({"new_password": ["Пароль должен быть на английском: используйте латинские буквы, цифры и символы."]})
    if any(char.isspace() for char in password):
        raise ValidationError({"new_password": ["Пароль не должен содержать пробелы."]})


def _invite_code():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


def _tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def _profile_payload(user, request):
    membership = FamilyMembership.objects.filter(user=user).select_related("family").first()
    family = membership.family if membership else None
    return {
        "user": UserSerializer(user, context={"request": request}).data,
        "family": FamilySerializer(family, context={"request": request}).data if family else None,
        "role": membership.role if membership else None,
    }


@api_view(["POST"])
@permission_classes([AllowAny])
@transaction.atomic
def register_view(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    email = data["email"].strip().lower()
    first_name = data["first_name"].strip()
    if not first_name:
        raise ValidationError({"first_name": ["Введите имя."]})
    if data["password"] != data["confirm_password"]:
        raise ValidationError({"confirm_password": ["Пароли не совпадают."]})
    if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
        raise ValidationError({"email": ["Пользователь с таким email уже зарегистрирован."]})

    user = User.objects.create_user(username=email, email=email, first_name=first_name, password=data["password"])
    initialize_user_workspace(user)
    return Response({"tokens": _tokens_for_user(user), "profile": _profile_payload(user, request)})


@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    user = User.objects.filter(email__iexact=data["email"].strip()).first()
    if not user or not user.check_password(data["password"]):
        raise ValidationError({"detail": "Неверный email или пароль."})
    initialize_user_workspace(user)
    return Response({"tokens": _tokens_for_user(user), "profile": _profile_payload(user, request)})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    return Response({"status": "ok"})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def validate_view(request):
    response = Response({"status": "ok"})
    response["X-User-Id"] = str(request.user.id)
    return response


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def profile_view(request):
    initialize_user_workspace(request.user)
    return Response(_profile_payload(request.user, request))


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def update_profile_view(request):
    user = request.user
    first_name = request.data.get("first_name", user.first_name).strip()
    if not first_name:
        raise ValidationError({"first_name": ["Введите имя."]})
    user.first_name = first_name
    if request.FILES.get("photo"):
        user.photo = request.FILES["photo"]
    user.save()
    return Response({"status": "ok", "user": UserSerializer(user, context={"request": request}).data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password_view(request):
    user = request.user
    current_password = request.data.get("current_password", "")
    new_password = request.data.get("new_password", "")
    confirm_password = request.data.get("confirm_password", "")
    if not user.check_password(current_password):
        raise ValidationError({"current_password": ["Текущий пароль введен неверно."]})
    if len(new_password) < 8:
        raise ValidationError({"new_password": ["Пароль слишком короткий: минимум 8 символов."]})
    _validate_english_password(new_password)
    if new_password != confirm_password:
        raise ValidationError({"confirm_password": ["Пароли не совпадают."]})
    user.password = make_password(new_password)
    user.save(update_fields=["password"])
    return Response({"status": "ok"})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@transaction.atomic
def create_family_view(request):
    user = request.user
    if FamilyMembership.objects.filter(user=user).exists():
        raise ValidationError({"detail": "Пользователь уже состоит в семье"})
    family = Family.objects.create(name=request.data.get("name", "Новая семья").strip() or "Новая семья", invite_code=_invite_code())
    FamilyMembership.objects.create(family=family, user=user, role=FamilyMembership.ROLE_ADMIN)
    initialize_family_workspace(family)
    return Response({"status": "ok", "family": FamilySerializer(family, context={"request": request}).data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def join_family_view(request):
    user = request.user
    if FamilyMembership.objects.filter(user=user).exists():
        raise ValidationError({"detail": "Пользователь уже состоит в семье"})
    family = Family.objects.filter(invite_code=request.data.get("invite_code", "").strip().upper()).first()
    if not family:
        raise ValidationError({"invite_code": ["Семья с таким кодом не найдена"]})
    FamilyMembership.objects.create(family=family, user=user, role=FamilyMembership.ROLE_MEMBER)
    initialize_family_workspace(family)
    return Response({"status": "ok"})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def leave_family_view(request):
    FamilyMembership.objects.filter(user=request.user).delete()
    return Response({"status": "ok"})


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def remove_member_view(request, membership_id):
    membership = FamilyMembership.objects.filter(user=request.user).select_related("family").first()
    if not membership or membership.role != FamilyMembership.ROLE_ADMIN:
        raise ValidationError({"detail": "Только администратор может удалять участников"})
    FamilyMembership.objects.filter(pk=membership_id, family=membership.family).exclude(user=request.user).delete()
    return Response({"status": "ok"})
