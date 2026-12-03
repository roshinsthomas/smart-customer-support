from django.contrib.auth import authenticate
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Company, User
from .permissions import IsAdminRole, IsStaffMember
from .serializers import CompanySerializer, StaffSerializer, UserSerializer
from tickets.models import Ticket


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
    qs = User.objects.filter(role__in=["admin", "employee"], is_active=True).order_by("username")
    return Response(UserSerializer(qs, many=True).data)


def _staff_queryset():
    return (
        # Django superusers are managed outside the app and can't be edited here.
        User.objects.filter(role__in=["admin", "employee"], is_superuser=False)
        .annotate(open_tickets=Count(
            "assigned_tickets",
            filter=Q(assigned_tickets__status__in=Ticket.UNRESOLVED_STATUSES),
        ))
        .order_by("-is_active", "username")
    )


@api_view(["GET", "POST"])
@permission_classes([IsAdminRole])
def staff_list(request):
    """Admin: list all support staff, or create an employee/admin."""
    if request.method == "POST":
        ser = StaffSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = ser.save()
        return Response(StaffSerializer(_staff_queryset().get(pk=user.pk)).data,
                        status=status.HTTP_201_CREATED)
    return Response(StaffSerializer(_staff_queryset(), many=True).data)


@api_view(["GET", "PATCH"])
@permission_classes([IsAdminRole])
def staff_detail(request, pk):
    """Admin: view or edit a staff member (name, email, role, active, password)."""
    user = get_object_or_404(_staff_queryset(), pk=pk)
    if request.method == "PATCH":
        ser = StaffSerializer(user, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        if user.pk == request.user.pk and (
            ser.validated_data.get("is_active") is False
            or ser.validated_data.get("role", "admin") != "admin"
        ):
            return Response({"detail": "You cannot deactivate or demote your own account."},
                            status=status.HTTP_400_BAD_REQUEST)
        # Password reset or deactivation signs the user out everywhere.
        revoke = "password" in ser.validated_data or ser.validated_data.get("is_active") is False
        ser.save()
        if revoke and user.pk != request.user.pk:
            Token.objects.filter(user=user).delete()
        user = _staff_queryset().get(pk=pk)
    return Response(StaffSerializer(user).data)


@api_view(["GET"])
@permission_classes([IsAdminRole])
def companies(request):
    return Response(CompanySerializer(Company.objects.all(), many=True).data)
