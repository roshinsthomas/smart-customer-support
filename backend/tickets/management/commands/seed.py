"""Seed demo data: users (admin, employees, company users), companies and hardcoded tickets.

Usage:  python manage.py seed           (wipes tickets/companies/non-superuser users first)
"""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import Company, User
from tickets.models import Message, Ticket, TicketEvent
from tickets.priority import compute_sla_due

COMPANIES = [
    ("Acme Corp", "enterprise"),
    ("Globex Bank", "enterprise"),
    ("Initech", "pro"),
    ("Umbrella Retail", "pro"),
    ("Hooli Startups", "free"),
]

STAFF = [
    # username, password, role, first, last
    ("admin", "admin123", "admin", "Alex", "Admin"),
    ("priya", "agent123", "employee", "Priya", "Nair"),
    ("sam", "agent123", "employee", "Sam", "Carter"),
    ("lee", "agent123", "employee", "Lee", "Wong"),
]

CUSTOMERS = [
    # username, password, company, first, last
    ("acme_user", "cust123", "Acme Corp", "John", "Miller"),
    ("acme_ops", "cust123", "Acme Corp", "Sara", "Lopez"),
    ("globex_user", "cust123", "Globex Bank", "Hans", "Becker"),
    ("initech_user", "cust123", "Initech", "Peter", "Gibbons"),
    ("umbrella_user", "cust123", "Umbrella Retail", "Claire", "Redfield"),
    ("hooli_user", "cust123", "Hooli Startups", "Gavin", "Belson"),
]

# (company, customer, title, description, category, severity, status, hours_ago,
#  hours_since_update, assignee, [messages as (author_type, text)])
TICKETS = [
    ("Acme Corp", "acme_user", "Production dashboard is down",
     "Our whole team gets a 503 error on the dashboard since this morning. Production is down for 400 users.",
     "outage", "critical", "open", 3, 3, None,
     [("customer", "Everything is down, please help ASAP!")]),
    ("Globex Bank", "globex_user", "Payment failed for all EU customers",
     "Card payments failed for every customer in Germany and France in the last hour. Error code PAY-502.",
     "billing", "critical", "in_progress", 2, 1, "priya",
     [("customer", "We are losing revenue every minute."),
      ("employee", "We are on it. Escalated to the payments team."),
      ("customer", "Any update?")]),
    ("Acme Corp", "acme_ops", "Possible security issue: unknown admin login",
     "We see an admin login from an IP in a country we don't operate in. Possible security breach.",
     "account", "critical", "open", 1, 1, None,
     [("customer", "Please check this urgently, could be a breach.")]),
    ("Initech", "initech_user", "Users can't log in after password reset",
     "After the forced password reset, around 30 users can't log in. They get 'invalid token'.",
     "account", "high", "in_progress", 10, 6, "sam",
     [("customer", "30 people are blocked."),
      ("employee", "Thanks Peter, can you send one affected username?"),
      ("customer", "Sure: m.bolton")]),
    ("Umbrella Retail", "umbrella_user", "Invoice shows wrong VAT",
     "Our November invoice applied 19% VAT instead of 20%. We need a corrected invoice for accounting.",
     "billing", "medium", "waiting_customer", 30, 28, "lee",
     [("customer", "Please correct the invoice."),
      ("employee", "Could you confirm your VAT number so we can reissue it?")]),
    ("Hooli Startups", "hooli_user", "How do I export reports to CSV?",
     "Is there a way to export the monthly report to CSV instead of PDF?",
     "question", "low", "open", 20, 20, None,
     [("customer", "Just a quick question, no rush.")]),
    ("Globex Bank", "globex_user", "API returns 500 on /transactions endpoint",
     "Since the last release our integration gets HTTP 500 errors on about 10% of calls to /transactions.",
     "bug", "high", "open", 9, 9, "priya",
     [("customer", "Logs attached in email, request IDs start with tx-77.")]),
    ("Acme Corp", "acme_user", "Report charts load slowly",
     "Charts on the analytics page take 20+ seconds to load. It works, just slow.",
     "bug", "medium", "in_progress", 26, 25, "sam",
     [("customer", "It's annoying for our managers."),
      ("employee", "We reproduced it and a fix is planned.")]),
    ("Initech", "initech_user", "Data loss after import",
     "We imported 5,000 contacts and around 800 are missing. Possible data loss in the import tool.",
     "bug", "high", "open", 5, 5, None,
     [("customer", "We need those contacts restored.")]),
    ("Umbrella Retail", "umbrella_user", "Add another admin seat",
     "We would like to add one more admin user to our plan. How do we do that?",
     "account", "low", "resolved", 50, 40, "lee",
     [("customer", "How do I add an admin?"),
      ("employee", "Go to Settings > Team > Invite and choose Admin role."),
      ("customer", "Done, thanks!")]),
    ("Hooli Startups", "hooli_user", "Mobile app crashes on Android 14",
     "The app crashes when opening the settings screen on Android 14 devices.",
     "bug", "medium", "open", 40, 40, None,
     [("customer", "Happens every time on Pixel 8.")]),
    ("Globex Bank", "globex_user", "Need GDPR data export for a customer",
     "One of our EU customers requested all personal data we store about them (GDPR Article 15).",
     "account", "high", "in_progress", 7, 3, "lee",
     [("customer", "Legal deadline is 30 days but we want it this week."),
      ("employee", "Export job started, will share a secure link.")]),
    ("Acme Corp", "acme_ops", "Webhook deliveries delayed",
     "Webhooks are arriving 10-15 minutes late since yesterday evening.",
     "bug", "high", "open", 4, 4, "sam",
     [("customer", "Our order sync depends on these webhooks.")]),
    ("Initech", "initech_user", "Double charged this month",
     "Our credit card was charged twice for the December subscription.",
     "billing", "high", "open", 12, 12, None,
     [("customer", "Please refund the duplicate charge.")]),
    ("Umbrella Retail", "umbrella_user", "Typo on the login page",
     "The login page says 'Pasword' instead of 'Password'.",
     "bug", "low", "open", 60, 60, None,
     [("customer", "Small thing, just letting you know.")]),
    ("Hooli Startups", "hooli_user", "Upgrade to Pro plan question",
     "What is the difference between Free and Pro in terms of API limits?",
     "question", "low", "closed", 100, 90, "priya",
     [("customer", "What are the Pro API limits?"),
      ("employee", "Pro allows 10,000 requests/hour vs 1,000 on Free."),
      ("customer", "Thanks!")]),
    ("Globex Bank", "globex_user", "SSO login intermittently failing",
     "Around 5% of our staff get an SSO error when logging in in the morning. Retrying works.",
     "account", "medium", "open", 15, 15, None,
     [("customer", "Annoying but there is a workaround (retry).")]),
    ("Acme Corp", "acme_user", "Request: dark mode",
     "Our team would love a dark mode in the web app.",
     "question", "low", "open", 80, 80, None,
     [("customer", "Feature request, low priority.")]),
    ("Initech", "initech_user", "Scheduled emails not sent",
     "Scheduled reminder emails did not go out last night for any of our users.",
     "outage", "high", "in_progress", 6, 2, "priya",
     [("customer", "None of the 2,000 reminders were sent."),
      ("employee", "Email queue was stuck, we restarted it and are re-sending now.")]),
    ("Umbrella Retail", "umbrella_user", "Store sync is down for 3 stores",
     "Inventory sync is down for 3 of our 40 stores. Others are fine.",
     "outage", "high", "open", 2, 2, None,
     [("customer", "Store IDs: 12, 18, 33.")]),
    ("Hooli Startups", "hooli_user", "Password reset email not received",
     "I requested a password reset 3 times and never got the email.",
     "account", "medium", "waiting_customer", 18, 16, "lee",
     [("customer", "No email arrived."),
      ("employee", "Could you check your spam folder and confirm the email address?")]),
    ("Globex Bank", "globex_user", "Audit log export timing out",
     "Exporting the audit log for the last 12 months times out after 60 seconds.",
     "bug", "medium", "open", 22, 22, "sam",
     [("customer", "Needed for our quarterly compliance review.")]),
    ("Acme Corp", "acme_ops", "Billing contact change",
     "Please change our billing contact to finance@acme.example.",
     "billing", "low", "resolved", 30, 20, "lee",
     [("customer", "Please update the billing contact."),
      ("employee", "Updated. You will receive the next invoice there.")]),
    ("Initech", "initech_user", "Search returns no results for names with accents",
     "Searching for 'José' returns nothing, but 'Jose' works.",
     "bug", "low", "open", 35, 35, None,
     [("customer", "Affects our Spanish-speaking customers.")]),
    ("Globex Bank", "globex_user", "Transfer page error for some accounts",
     "Some account holders see an error on the transfer page. Payment failed message appears.",
     "billing", "high", "open", 1, 1, None,
     [("customer", "Seems to affect business accounts only.")]),
]


class Command(BaseCommand):
    help = "Seed demo users, companies and tickets (hardcoded test data)."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed wipes data and uses demo passwords; run only with DJANGO_DEBUG=true.")
        now = timezone.now()

        Ticket.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()
        Company.objects.all().delete()

        companies = {name: Company.objects.create(name=name, tier=tier) for name, tier in COMPANIES}

        users = {}
        for username, pwd, role, first, last in STAFF:
            u = User(username=username, role=role, first_name=first, last_name=last,
                     email=f"{username}@support.example", is_staff=(role == "admin"))
            u.set_password(pwd)
            u.save()
            users[username] = u
        for username, pwd, company, first, last in CUSTOMERS:
            u = User(username=username, role="customer", company=companies[company],
                     first_name=first, last_name=last, email=f"{username}@client.example")
            u.set_password(pwd)
            u.save()
            users[username] = u

        for (company, customer, title, desc, cat, sev, status, hours_ago, hours_upd,
             assignee, msgs) in TICKETS:
            created = now - timedelta(hours=hours_ago)
            updated = now - timedelta(hours=hours_upd)
            comp = companies[company]
            t = Ticket.objects.create(
                title=title, description=desc, company=comp, created_by=users[customer],
                assignee=users.get(assignee) if assignee else None,
                category=cat, severity=sev, status=status,
                created_at=created, updated_at=updated,
                sla_due_at=compute_sla_due(created, sev, comp.tier),
                resolved_at=updated if status in ("resolved", "closed") else None,
            )
            TicketEvent.objects.create(ticket=t, actor=users[customer], type="created",
                                       to_value="open", created_at=created)
            if assignee:
                TicketEvent.objects.create(ticket=t, actor=users["admin"], type="assigned",
                                           to_value=assignee,
                                           created_at=created + timedelta(minutes=10))
            if status != "open":
                TicketEvent.objects.create(ticket=t, actor=users.get(assignee) or users["admin"],
                                           type="status_changed", from_value="open",
                                           to_value=status, created_at=updated)

            # Spread messages between creation and last update.
            span = max((updated - created).total_seconds(), 60 * len(msgs))
            for i, (author_type, body) in enumerate(msgs):
                at = created + timedelta(seconds=span * i / max(len(msgs), 1))
                author = users[customer] if author_type == "customer" else users.get(assignee)
                Message.objects.create(ticket=t, author=author, author_type=author_type,
                                       body=body, created_at=at)
                if author_type == "employee" and t.first_response_at is None:
                    t.first_response_at = at
                    t.save(update_fields=["first_response_at"])

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(companies)} companies, {len(users)} users, {len(TICKETS)} tickets."
        ))
