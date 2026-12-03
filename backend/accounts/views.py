from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Company, User
from .permissions import IsAdminRole, IsStaffMember
from .serializers import CompanySerializer, UserSerializer


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    """POST /api/login/  {username, password} -> {token, user}"""
    user = authenticate(
        username=request.data.get("username", ""),
        password=request.data.get("password", ""),
    )
    if user is None:
        return Response({"detail": "Invalid username or password."},
                        status=status.HTTP_400_BAD_REQUEST)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data})


@api_view(["POST"])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
def me(request):
    return Response(UserSerializer(request.user).data)


@api_view(["GET"])
@permission_classes([IsStaffMember])
def employees(request):
    qs = User.objects.filter(role__in=["admin", "employee"]).order_by("username")
    return Response(UserSerializer(qs, many=True).data)


@api_view(["GET"])
@permission_classes([IsAdminRole])
def companies(request):
    return Response(CompanySerializer(Company.objects.all(), many=True).data)
