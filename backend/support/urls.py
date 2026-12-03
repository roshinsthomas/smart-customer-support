from django.contrib import admin
from django.urls import path

from accounts import views as account_views
from tickets import views as ticket_views

urlpatterns = [
    path("admin/", admin.site.urls),
    # Auth & users
    path("api/login/", account_views.login),
    path("api/logout/", account_views.logout),
    path("api/me/", account_views.me),
    path("api/users/employees/", account_views.employees),
    path("api/companies/", account_views.companies),
    path("api/staff/", account_views.staff_list),
    path("api/staff/<int:pk>/", account_views.staff_detail),
    # Tickets
    path("api/tickets/", ticket_views.ticket_list),
    path("api/tickets/<int:pk>/", ticket_views.ticket_detail),
    path("api/tickets/<int:pk>/messages/", ticket_views.ticket_messages),
    path("api/tickets/<int:pk>/events/", ticket_views.ticket_events),
    path("api/tickets/<int:pk>/ai/triage/", ticket_views.ai_triage),
    path("api/tickets/<int:pk>/ai/draft-reply/", ticket_views.ai_draft_reply),
    # Dashboard
    path("api/dashboard/", ticket_views.dashboard),
]
