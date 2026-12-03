# Smart Customer Support

Support ticket app: helps employees decide which customer requests to handle first,
makes urgent ones stand out, and tracks unresolved requests until they are closed.
Each ticket has a chat (customer <-> employee) with Claude-powered AI assist.

## Stack
- `backend/` — Django 5 + Django REST Framework, PostgreSQL, token auth, Anthropic Python SDK
- `frontend/` — React 19 + Vite + React Router (plain JS, no UI library; styles in `src/index.css`)
- `documentation/` — README, Technical Design Document (generated `.docx` + `.pdf`)

## Run
```bash
# backend (from backend/)
.venv/Scripts/activate            # Windows Git Bash; PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed             # wipes + reloads demo data
python manage.py runserver        # http://127.0.0.1:8000

# frontend (from frontend/)
npm install
npm run dev                       # http://localhost:5173, /api proxied to :8000
npm run build                     # type/bundle check
```
Config lives in `backend/.env` (copy `.env.example`). Never commit `.env`.

## Demo logins (from `seed`)
admin/admin123 · employees priya, sam, lee / agent123 · customers acme_user, acme_ops,
globex_user, initech_user, umbrella_user, hooli_user / cust123

## Architecture rules
- **Roles** on custom user `accounts.User.role`: `admin`, `employee`, `customer`.
  `user.is_staff_member` = admin or employee. Customers have `company`.
- **Visibility**: always fetch tickets through `tickets.views.scoped_tickets(user)` /
  `get_ticket(user, pk)`. Customers only see their company's tickets (others → 404).
- **Priority** logic lives only in `tickets/priority.py` (`compute_priority`, SLA, stale).
  Score is computed on read, never stored. Change weights there and update the design doc.
- **Status changes, assignment, severity** go only through `tickets/workflow.py` so they are
  validated against `TRANSITIONS` and logged as `TicketEvent`.
- **AI** in `tickets/ai.py`: model from `settings.AI_MODEL` (default `claude-opus-5-5`).
  AI only suggests; employees apply. Without `ANTHROPIC_API_KEY` or on API error, return
  the rule-based fallback with `source: "rule-based"` — never fail the request.
- API routes are all in `support/urls.py` under `/api/`. Login is `POST /api/login/`.
- Staff management: admin-only `/api/staff/` (`accounts.views.staff_list/staff_detail`, `StaffSerializer`).
  Deactivate (`is_active=False`, token deleted) instead of deleting users; admins cannot deactivate/demote themselves.

## Conventions
- Function-based DRF views with `@api_view`; serializers in `serializers.py`.
- Frontend calls the API only through `src/api.js` (axios); auth state via `useAuth()` in `src/auth.jsx`.
- Only the auth token goes in localStorage. Never store user details there; they stay in React state and are re-fetched from `/api/me/`.
- `ANTHROPIC_API_KEY=your_...` placeholder (or empty) means "no key": AI uses the rule-based fallback.
- Lists poll every 10s (`usePolling`) — no websockets.
- Keep the Technical Design Document (`documentation/build_docs.py`) in sync with API/model changes,
  then regenerate: `python documentation/build_docs.py`.

## Future scope (not implemented)
Full list and roadmap: README section 16 and `FUTURE_SCOPE` / `ROADMAP` in `documentation/build_docs.py`
(keep both in sync). Highlights: RAG customer care assistant with FAQ and "I don't know" rule,
JWT auth, scaling (stored priority score, pagination, background jobs, caching, websockets),
Docker, Swagger, tests + CI.
