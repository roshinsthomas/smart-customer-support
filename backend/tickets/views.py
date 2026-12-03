from collections import Counter

from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from accounts.models import Company, User
from accounts.permissions import IsStaffMember
from . import ai, workflow
from .models import Message, Ticket, TicketEvent
from .priority import TIER_RANK, compute_priority, compute_sla_due, is_stale, sla_info
from .serializers import (
    MessageSerializer, TicketCreateSerializer, TicketDetailSerializer,
    TicketEventSerializer, TicketListSerializer, TicketUpdateSerializer,
)

ORDERINGS = {
    "priority": lambda t: compute_priority(t)["score"],
    "created_at": lambda t: t.created_at,
    "tier": lambda t: (TIER_RANK.get(t.company.tier, 0), compute_priority(t)["score"]),
}


def scoped_tickets(user):
    """Role-based visibility: customers only ever see their own company's tickets."""
    qs = Ticket.objects.select_related("company", "assignee", "created_by")
    if user.is_staff_member:
        return qs
    if user.company_id is None:
        return qs.none()
    return qs.filter(company_id=user.company_id)


def get_ticket(user, pk):
    return get_object_or_404(scoped_tickets(user), pk=pk)


@api_view(["GET", "POST"])
def ticket_list(request):
    if request.method == "POST":
        return _create_ticket(request)

    qs = scoped_tickets(request.user)
    params = request.query_params
    if params.get("status"):
        qs = qs.filter(status__in=params["status"].split(","))
    if params.get("unresolved") == "true":
        qs = qs.filter(status__in=Ticket.UNRESOLVED_STATUSES)
    if params.get("assignee") == "me":
        qs = qs.filter(assignee=request.user)

    tickets = list(qs)
    if params.get("level"):
        wanted = params["level"].upper().split(",")
        tickets = [t for t in tickets if compute_priority(t)["level"] in wanted]

    ordering = params.get("ordering", "-priority")
    key = ORDERINGS.get(ordering.lstrip("-"))
    if key is None:
        raise ValidationError({"ordering": f"Use one of: {', '.join(ORDERINGS)} (prefix - for descending)."})
    tickets.sort(key=key, reverse=ordering.startswith("-"))

    return Response(TicketListSerializer(tickets, many=True).data)


def _create_ticket(request):
    user = request.user
    ser = TicketCreateSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    data = ser.validated_data

    if user.role == "customer":
        company = user.company
        if company is None:
            raise PermissionDenied("Your account is not linked to a company.")
    elif user.role == "admin":
        company = get_object_or_404(Company, pk=data.get("company_id"))
    else:
        raise PermissionDenied("Only customers and admins can create tickets.")

    now = timezone.now()
    severity = data.get("severity", Ticket.Severity.MEDIUM)
    ticket = Ticket.objects.create(
        title=data["title"], description=data["description"],
        category=data.get("category", Ticket.Category.QUESTION), severity=severity,
        company=company, created_by=user, created_at=now, updated_at=now,
        sla_due_at=compute_sla_due(now, severity, company.tier),
    )
    workflow.log_event(ticket, user, TicketEvent.Type.CREATED, "", ticket.status)
    return Response(TicketDetailSerializer(ticket, context={"request": request}).data,
                    status=status.HTTP_201_CREATED)


@api_view(["GET", "PATCH"])
def ticket_detail(request, pk):
    ticket = get_ticket(request.user, pk)
    if request.method == "PATCH":
        ser = TicketUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        user = request.user

        if not user.is_staff_member and set(data) - {"status"}:
            raise PermissionDenied("Customers can only close or reopen their tickets.")
        if "assignee_id" in data:
            if user.role != "admin" and data["assignee_id"] not in (None, user.id):
                raise PermissionDenied("Employees can only assign tickets to themselves.")
            assignee = None
            if data["assignee_id"] is not None:
                assignee = get_object_or_404(
                    User, pk=data["assignee_id"], role__in=["admin", "employee"]
                )
            workflow.assign(ticket, assignee, user)
        if "severity" in data:
            workflow.change_severity(ticket, data["severity"], user)
        if "status" in data:
            try:
                workflow.change_status(ticket, data["status"], user)
            except workflow.TransitionError as exc:
                raise ValidationError({"status": str(exc)})
        ticket.refresh_from_db()

    return Response(TicketDetailSerializer(ticket, context={"request": request}).data)


@api_view(["GET", "POST"])
def ticket_messages(request, pk):
    ticket = get_ticket(request.user, pk)
    if request.method == "POST":
        ser = MessageSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        now = timezone.now()
        author_type = (Message.AuthorType.EMPLOYEE if request.user.is_staff_member
                       else Message.AuthorType.CUSTOMER)
        msg = Message.objects.create(
            ticket=ticket, author=request.user, author_type=author_type,
            body=ser.validated_data["body"], created_at=now,
        )
        if author_type == Message.AuthorType.EMPLOYEE and ticket.first_response_at is None:
            ticket.first_response_at = now
        ticket.updated_at = now
        ticket.save()
        return Response(MessageSerializer(msg).data, status=status.HTTP_201_CREATED)

    msgs = ticket.messages.select_related("author", "author__company")
    return Response(MessageSerializer(msgs, many=True).data)


@api_view(["GET"])
@permission_classes([IsStaffMember])
def ticket_events(request, pk):
    ticket = get_ticket(request.user, pk)
    return Response(TicketEventSerializer(ticket.events.select_related("actor"), many=True).data)


@api_view(["POST"])
@permission_classes([IsStaffMember])
def ai_triage(request, pk):
    ticket = get_ticket(request.user, pk)
    suggestion = ai.triage(ticket)
    ticket.ai_suggestion = suggestion
    ticket.save(update_fields=["ai_suggestion"])
    return Response(suggestion)


@api_view(["POST"])
@permission_classes([IsStaffMember])
def ai_draft_reply(request, pk):
    ticket = get_ticket(request.user, pk)
    return Response(ai.draft_reply(ticket))


@api_view(["GET"])
@permission_classes([IsStaffMember])
def dashboard(request):
    now = timezone.now()
    all_tickets = list(Ticket.objects.select_related("company", "assignee"))
    unresolved = [t for t in all_tickets if t.is_unresolved]

    scored = sorted(unresolved, key=lambda t: compute_priority(t, now)["score"], reverse=True)
    levels = Counter(compute_priority(t, now)["level"] for t in unresolved)
    breached = sum(1 for t in unresolved if sla_info(t, now)["breached"])
    stale = sum(1 for t in unresolved if is_stale(t, now))
    oldest_hours = (
        int(max((now - t.created_at).total_seconds() for t in unresolved) / 3600) if unresolved else 0
    )

    load = (
        User.objects.filter(role__in=["admin", "employee"])
        .annotate(open_count=Count(
            "assigned_tickets",
            filter=Q(assigned_tickets__status__in=Ticket.UNRESOLVED_STATUSES),
        ))
        .order_by("-open_count", "username")
    )

    return Response({
        "top_urgent": TicketListSerializer(scored[:10], many=True).data,
        "counts": {
            "unresolved": len(unresolved),
            "urgent": levels.get("URGENT", 0),
            "high": levels.get("HIGH", 0),
            "sla_breached": breached,
            "stale": stale,
            "unassigned": sum(1 for t in unresolved if t.assignee_id is None),
            "oldest_unresolved_hours": oldest_hours,
            "my_open": sum(1 for t in unresolved if t.assignee_id == request.user.id),
        },
        "by_status": dict(Counter(t.status for t in all_tickets)),
        "employee_load": [
            {"id": u.id, "username": u.username, "open_count": u.open_count} for u in load
        ],
    })
