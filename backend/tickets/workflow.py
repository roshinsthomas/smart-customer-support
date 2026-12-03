"""Ticket status lifecycle. All status / assignment / severity changes go through here
so that every change is validated and written to the audit trail (TicketEvent)."""

from django.utils import timezone

from .models import Ticket, TicketEvent
from .priority import compute_sla_due

S = Ticket.Status

TRANSITIONS = {
    S.OPEN: {S.IN_PROGRESS, S.WAITING_CUSTOMER, S.RESOLVED},
    S.IN_PROGRESS: {S.WAITING_CUSTOMER, S.RESOLVED, S.OPEN},
    S.WAITING_CUSTOMER: {S.IN_PROGRESS, S.RESOLVED},
    S.RESOLVED: {S.CLOSED, S.OPEN},
    S.CLOSED: {S.OPEN},
}

# Customers may only close a resolved ticket or reopen it.
CUSTOMER_TRANSITIONS = {
    S.RESOLVED: {S.CLOSED, S.OPEN},
    S.CLOSED: {S.OPEN},
}


class TransitionError(ValueError):
    pass


def allowed_next(ticket, user):
    table = TRANSITIONS if user.is_staff_member else CUSTOMER_TRANSITIONS
    return sorted(table.get(ticket.status, set()))


def log_event(ticket, actor, type_, from_value="", to_value=""):
    return TicketEvent.objects.create(
        ticket=ticket, actor=actor, type=type_,
        from_value=str(from_value or ""), to_value=str(to_value or ""),
        created_at=timezone.now(),
    )


def change_status(ticket, new_status, actor):
    if new_status == ticket.status:
        return
    if new_status not in allowed_next(ticket, actor):
        raise TransitionError(f"Cannot move ticket from '{ticket.status}' to '{new_status}'.")
    old = ticket.status
    now = timezone.now()
    ticket.status = new_status
    if new_status == S.RESOLVED:
        ticket.resolved_at = now
    elif new_status == S.OPEN:
        # Reopened: clear resolution and give a fresh SLA window.
        ticket.resolved_at = None
        ticket.sla_due_at = compute_sla_due(now, ticket.severity, ticket.company.tier)
    ticket.updated_at = now
    ticket.save()
    log_event(ticket, actor, TicketEvent.Type.STATUS_CHANGED, old, new_status)


def assign(ticket, assignee, actor):
    if ticket.assignee_id == (assignee.id if assignee else None):
        return
    old = ticket.assignee.username if ticket.assignee else ""
    ticket.assignee = assignee
    ticket.updated_at = timezone.now()
    ticket.save()
    log_event(ticket, actor, TicketEvent.Type.ASSIGNED, old, assignee.username if assignee else "")


def change_severity(ticket, severity, actor):
    if severity == ticket.severity:
        return
    old = ticket.severity
    ticket.severity = severity
    ticket.sla_due_at = compute_sla_due(ticket.created_at, severity, ticket.company.tier)
    ticket.updated_at = timezone.now()
    ticket.save()
    log_event(ticket, actor, TicketEvent.Type.SEVERITY_CHANGED, old, severity)
