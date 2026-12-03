from django.contrib import admin

from .models import Message, Ticket, TicketEvent


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "company", "severity", "status", "assignee", "created_at", "sla_due_at")
    list_filter = ("status", "severity", "category", "company__tier")
    search_fields = ("title", "description")
    inlines = [MessageInline]


@admin.register(TicketEvent)
class TicketEventAdmin(admin.ModelAdmin):
    list_display = ("ticket", "type", "actor", "from_value", "to_value", "created_at")
