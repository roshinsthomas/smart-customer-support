# Smart Customer Support

A web app that helps a support team decide **which customer requests to handle first**, makes
**urgent requests stand out**, and **tracks unresolved requests until they are closed**.
Every ticket has a chat between the customer and support, with optional **AI assist (Claude)**
for triage and reply drafts.

- **Stack:** React (Vite) + Axios · Django REST Framework · PostgreSQL · Anthropic Claude API
- **Design doc:** [`documentation/Technical_Design_Document.pdf`](documentation/Technical_Design_Document.pdf)
  (also `.docx`) — architecture, ER diagram, API endpoints, prioritisation, lifecycle.

## How it works (short)
**Prioritisation** — every ticket gets a score, recomputed on each request:
severity (critical 50 / high 35 / medium 20 / low 5) + customer tier (enterprise 20 / pro 10)
+ category (outage 15 / billing 10 / account 5) + age (+2/hour, max 20)
+ SLA (breached 25 / due within 1h 15) + urgent keywords (+10).
Level: **URGENT ≥ 80**, HIGH ≥ 55, MEDIUM ≥ 30, LOW. The UI shows the reasons behind each score.

**Urgent ones stand out** — dashboard opens with the **Top 10 most urgent** requests;
red pulsing URGENT badge, red rows, SLA countdown, red **BREACHED** and grey **STALE** tags.

**Tracking until closed** — status workflow (Open → In progress / Waiting on customer →
Resolved → Closed, reopen allowed), enforced server-side; SLA deadlines; stale detection
(24h no update); full audit history; per-employee "My tickets" with sorting by priority, time, tier.

## Roles
| Role | Can |
|---|---|
| Admin | everything, assign tickets to anyone, add / edit / deactivate employees (Employees page) |
| Employee | work all tickets, take tickets, chat, AI assist, dashboard |
| Customer (company user) | create requests, see only own company's tickets, chat, close/reopen |

## Setup
Prerequisites: Python 3.11+, Node 20+, PostgreSQL.

1. Create a database `support_db` (e.g. in pgAdmin).
2. Backend:
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   copy .env.example .env          # then set DB_USER, DB_PASSWORD, optional ANTHROPIC_API_KEY
   python manage.py migrate
   python manage.py seed           # demo users, companies, 25 tickets
   python manage.py runserver
   ```
3. Frontend (new terminal):
   ```bash
   cd frontend
   npm install
   npm run dev                     # open http://localhost:5173
   ```

## Demo logins
| Username | Password | Role |
|---|---|---|
| admin | admin123 | Admin |
| priya, sam, lee | agent123 | Employee |
| acme_user, acme_ops, globex_user, initech_user, umbrella_user, hooli_user | cust123 | Customer |

## AI
Set `ANTHROPIC_API_KEY` in `backend/.env` to enable Claude (`claude-opus-5-5`).
Without a key, triage and reply drafts use built-in keyword rules and templates (labelled *rule-based*).
The AI only suggests — an employee always applies or sends.

## Regenerate the design document
```bash
pip install -r documentation/requirements.txt
python documentation/build_docs.py      # PDF needs Microsoft Word installed (docx2pdf)
```

## Future scope
Docker / docker-compose, Swagger/OpenAPI (drf-spectacular), websockets for live chat,
email intake, SLA notifications & escalation, ML-based priority, SSO, automated tests & CI.
