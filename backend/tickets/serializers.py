from rest_framework import serializers

from accounts.serializers import UserSerializer
from .models import Message, Ticket, TicketEvent
from .priority import compute_priority, is_stale, sla_info


class TicketListSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)
    tier = serializers.CharField(source="company.tier", read_only=True)
    assignee = UserSerializer(read_only=True)
    priority = serializers.SerializerMethodField()
    sla = serializers.SerializerMethodField()
    stale = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = [
            "id", "title", "company_name", "tier", "category", "severity", "status",
            "assignee", "created_at", "updated_at", "priority", "sla", "stale",
        ]

    def get_priority(self, obj):
        return compute_priority(obj)

    def get_sla(self, obj):
        return sla_info(obj)

    def get_stale(self, obj):
        return is_stale(obj)


class TicketDetailSerializer(TicketListSerializer):
    created_by = UserSerializer(read_only=True)
    allowed_next_statuses = serializers.SerializerMethodField()

    class Meta(TicketListSerializer.Meta):
        fields = TicketListSerializer.Meta.fields + [
            "description", "created_by", "first_response_at", "resolved_at",
            "ai_suggestion", "allowed_next_statuses",
        ]

    def get_allowed_next_statuses(self, obj):
        from .workflow import allowed_next
        return allowed_next(obj, self.context["request"].user)


class TicketCreateSerializer(serializers.ModelSerializer):
    company_id = serializers.IntegerField(required=False)

    class Meta:
        model = Ticket
        fields = ["title", "description", "category", "severity", "company_id"]


class TicketUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Ticket.Status.choices, required=False)
    severity = serializers.ChoiceField(choices=Ticket.Severity.choices, required=False)
    assignee_id = serializers.IntegerField(required=False, allow_null=True)


class MessageSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = Message
        fields = ["id", "author", "author_type", "body", "created_at"]
        read_only_fields = ["id", "author", "author_type", "created_at"]


class TicketEventSerializer(serializers.ModelSerializer):
    actor = serializers.CharField(source="actor.username", default=None, read_only=True)

    class Meta:
        model = TicketEvent
        fields = ["id", "type", "actor", "from_value", "to_value", "created_at"]
