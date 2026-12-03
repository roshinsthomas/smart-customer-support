from django.conf import settings
from django.db import models


class Ticket(models.Model):
    """One customer support request."""

    class Category(models.TextChoices):
        OUTAGE = "outage", "Outage"
        BUG = "bug", "Bug"
        BILLING = "billing", "Billing"
        ACCOUNT = "account", "Account"
        QUESTION = "question", "Question"

    class Severity(models.TextChoices):
        CRITICAL = "critical", "Critical"
        HIGH = "high", "High"
        MEDIUM = "medium", "Medium"
        LOW = "low", "Low"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In progress"
        WAITING_CUSTOMER = "waiting_customer", "Waiting on customer"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    UNRESOLVED_STATUSES = (Status.OPEN, Status.IN_PROGRESS, Status.WAITING_CUSTOMER)

    title = models.CharField(max_length=200)
    description = models.TextField()
    company = models.ForeignKey(
        "accounts.Company", on_delete=models.CASCADE, related_name="tickets"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name="created_tickets",
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="assigned_tickets",
    )
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.QUESTION)
    severity = models.CharField(max_length=20, choices=Severity.choices, default=Severity.MEDIUM)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()
    first_response_at = models.DateTimeField(null=True, blank=True)
    sla_due_at = models.DateTimeField()
    resolved_at = models.DateTimeField(null=True, blank=True)
    ai_suggestion = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_unresolved(self):
        return self.status in self.UNRESOLVED_STATUSES

    def __str__(self):
        return f"#{self.pk} {self.title}"


class Message(models.Model):
    """A chat message on a ticket."""

    class AuthorType(models.TextChoices):
        EMPLOYEE = "employee", "Employee"
        CUSTOMER = "customer", "Customer"
        AI = "ai", "AI"

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    author_type = models.CharField(max_length=20, choices=AuthorType.choices)
    body = models.TextField()
    created_at = models.DateTimeField()

    class Meta:
        ordering = ["created_at"]


class TicketEvent(models.Model):
    """Audit trail entry: every change to a ticket is recorded."""

    class Type(models.TextChoices):
        CREATED = "created", "Created"
        STATUS_CHANGED = "status_changed", "Status changed"
        ASSIGNED = "assigned", "Assigned"
        SEVERITY_CHANGED = "severity_changed", "Severity changed"

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    type = models.CharField(max_length=30, choices=Type.choices)
    from_value = models.CharField(max_length=100, blank=True)
    to_value = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField()

    class Meta:
        ordering = ["created_at"]
