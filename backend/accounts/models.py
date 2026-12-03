from django.contrib.auth.models import AbstractUser
from django.db import models


class Company(models.Model):
    """A client company whose users raise support requests."""

    class Tier(models.TextChoices):
        FREE = "free", "Free"
        PRO = "pro", "Pro"
        ENTERPRISE = "enterprise", "Enterprise"

    name = models.CharField(max_length=120, unique=True)
    tier = models.CharField(max_length=20, choices=Tier.choices, default=Tier.FREE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "companies"

    def __str__(self):
        return f"{self.name} ({self.tier})"


class User(AbstractUser):
    """Custom user with a role. Customers belong to a company."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        EMPLOYEE = "employee", "Employee"
        CUSTOMER = "customer", "Customer"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    company = models.ForeignKey(
        Company, null=True, blank=True, on_delete=models.SET_NULL, related_name="users"
    )

    @property
    def is_staff_member(self):
        """Admins and employees work on the support side."""
        return self.role in (self.Role.ADMIN, self.Role.EMPLOYEE)

    def __str__(self):
        return f"{self.username} ({self.role})"
