# Backend notes

- Django project `support`; apps `accounts` (User, Company, login/me/employees/companies) and
  `tickets` (Ticket, Message, TicketEvent, priority, workflow, AI, dashboard, seed).
- `AUTH_USER_MODEL = "accounts.User"` — never import `django.contrib.auth.models.User`;
  use `accounts.models.User` or `settings.AUTH_USER_MODEL`.
- Ticket timestamps (`created_at`, `updated_at`) are set explicitly (not auto_now) so the seed
  can create aged tickets. Set `updated_at = timezone.now()` whenever a ticket changes.
- Sorting by priority/tier happens in Python after scoping (score is computed, not stored).
- Run `python manage.py check` and `python manage.py makemigrations --check` after model edits.
- Use the venv interpreter: `.venv/Scripts/python.exe manage.py ...`.
