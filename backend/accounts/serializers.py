from rest_framework import serializers

from .models import Company, User


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ["id", "name", "tier"]


class UserSerializer(serializers.ModelSerializer):
    company = CompanySerializer(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "role", "company"]


class StaffSerializer(serializers.ModelSerializer):
    """Admin-managed support staff (role admin or employee)."""

    password = serializers.CharField(write_only=True, required=False, min_length=8,
                                     style={"input_type": "password"})
    role = serializers.ChoiceField(choices=[("employee", "Employee"), ("admin", "Admin")],
                                   default="employee")
    open_tickets = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "role",
                  "is_active", "password", "date_joined", "open_tickets"]
        read_only_fields = ["id", "date_joined"]

    def validate(self, attrs):
        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError({"password": "Password is required for a new employee."})
        return attrs

    def create(self, validated):
        password = validated.pop("password")
        user = User(**validated, company=None)
        user.is_staff = validated.get("role") == "admin"
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated):
        password = validated.pop("password", None)
        for k, v in validated.items():
            setattr(instance, k, v)
        instance.is_staff = instance.role == "admin"
        if password:
            instance.set_password(password)
        instance.save()
        return instance
