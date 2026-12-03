# Smart Customer Support

A web application that helps a support team manage customer requests (tickets). It answers three
questions:

1. **Which request should be handled first?** Every ticket gets an explainable priority score.
2. **How do urgent requests stand out?** A Top 10 urgent list, colour-coded priority and SLA countdowns.
3. **How are unresolved requests tracked until closed?** A status workflow, SLA deadlines, stale
   detection and a full audit history.

Each ticket has a chat between the customer and support staff, with optional AI assistance (Claude)
for triage and reply drafting.

- **Repository:** https://github.com/roshinsthomas/smart-customer-support
- **Live demo:** _link to be added_
- **Technical Design Document:** [PDF](documentation/Technical_Design_Document.pdf) ·
  [Word](documentation/Technical_Design_Document.docx) (includes the ER, architecture and lifecycle diagrams)

---

## Contents
1. [Overview](#1-overview)
2. [Scope and assumptions](#2-scope-and-assumptions)
3. [Tech stack](#3-tech-stack)
4. [Architecture](#4-architecture)
5. [Users, roles and permissions](#5-users-roles-and-permissions)
6. [User flows](#6-user-flows)
7. [Data model](#7-data-model)
8. [Prioritisation](#8-prioritisation)
9. [How urgent requests stand out](#9-how-urgent-requests-stand-out)
10. [Tracking unresolved requests](#10-tracking-unresolved-requests)
11. [API endpoints](#11-api-endpoints)
12. [Chat and AI](#12-chat-and-ai)
13. [Security and privacy](#13-security-and-privacy)
14. [Setup and running](#14-setup-and-running)
15. [Demo logins and test checklist](#15-demo-logins-and-test-checklist)
16. [Future scope](#16-future-scope)

---

## 1. Overview

**Problem**
- Many requests arrive at once, and some are urgent (outages, failed payments, security issues).
- Employees need a clear, explainable order of work rather than first-come-first-served.
- Unresolved requests must not be forgotten, and every change must be traceable.

**Goals**
- An automatic, explainable priority score for every ticket.
- Urgent tickets highlighted and listed first (Top 10 on the dashboard).
- Status workflow, SLA deadlines, stale detection and a full audit trail.
- Role-based access for admins, employees and customers (company users).
- A chat on every ticket, with AI-suggested triage and reply drafts. A person always decides.

## 2. Scope and assumptions
- **In scope:** login, roles, employee management, tickets, priority, SLA, workflow, chat, AI assist, dashboard.
- Test data (users, companies, tickets, messages) is hardcoded in a seed command.
- One support team; each customer user belongs to one company; English only.
- Chat and lists refresh by polling every 10 seconds (no websockets).
- AI is optional: without an API key, a rule-based fallback is used.

## 3. Tech stack

| Layer | Technology | Why |
|---|---|---|
| Frontend | React 19, Vite, React Router, Axios | Fast dev server, simple routing, one HTTP client with an auth interceptor |
| Styling | Plain CSS, Barlow / Barlow Condensed fonts | No UI library needed; full control of the look |
| Backend | Python, Django 5, Django REST Framework | Built-in auth, ORM and admin; quick to build APIs |
| Database | PostgreSQL | Reliable relational database with JSON fields |
| Auth | DRF token authentication | Simple per-user token for a single-page app |
| AI | Anthropic Python SDK, model `claude-opus-5-5` | Structured triage output and reply drafting |
| Config | python-dotenv (`backend/.env`) | Secrets kept out of source control |
| Docs | python-docx, matplotlib, docx2pdf | Design document and diagrams generated from code |
| Tooling | Git, GitHub, Python venv, npm, oxlint | Reproducible environments |

## 4. Architecture

```
 Browser (customer / employee / admin)
        │  HTTPS
        ▼
 React SPA (Vite)  ── login, dashboard, tickets, chat, employees
        │  JSON over /api/*  (Authorization: Token <token>)
        ▼
 Django REST API  ── token auth, role-based scoping, priority, workflow, audit log
        │                               │
        ▼ ORM                           ▼ only when an employee clicks an AI button
 PostgreSQL                      Claude API (claude-opus-5-5)
```

The API checks login and role on every request and computes priority when tickets are read.
In development, Vite forwards `/api` requests to Django on port 8000.

**Project structure**
```
Project/
  backend/              Django project "support"
    accounts/           custom User, Company, login/me, staff management
    tickets/            Ticket, Message, TicketEvent
                        priority.py (scoring + SLA), workflow.py (status rules + audit),
                        ai.py (Claude + fallback), views.py, management/commands/seed.py
  frontend/             React app: src/pages, src/components.jsx, src/api.js, src/auth.jsx
  documentation/        Technical Design Document (.docx/.pdf), build_docs.py, diagrams/
  CLAUDE.md             guide for AI coding assistants working on the repo
```

## 5. Users, roles and permissions

| Role | Who | Main capabilities |
|---|---|---|
| Admin | Support manager | Everything an employee can do, plus: assign tickets to anyone, create tickets for any company, add / edit / deactivate employees |
| Employee | Support agent | See all tickets, take tickets, change status and severity, chat, use AI, dashboard |
| Customer | User at a client company | Create requests, see only their own company's tickets, chat, close or reopen resolved tickets |

| Action | Admin | Employee | Customer |
|---|---|---|---|
| Log in, view own profile | ✔ | ✔ | ✔ |
| View tickets | All | All | Own company only |
| Create ticket | ✔ (any company) | ✘ | ✔ (own company) |
| Change status | ✔ (workflow rules) | ✔ (workflow rules) | Close / reopen only |
| Change severity | ✔ | ✔ | ✘ |
| Assign ticket | Anyone | Self only | ✘ |
| Chat on ticket | ✔ | ✔ | ✔ |
| AI triage / draft reply | ✔ | ✔ | ✘ |
| Audit history, dashboard | ✔ | ✔ | ✘ |
| Add / edit / deactivate employees | ✔ | ✘ | ✘ |

Every ticket query goes through one scoping function. A customer asking for another company's
ticket gets **404**, so the system doesn't reveal that the ticket exists. Staff-only and admin-only
endpoints use DRF permission classes.

## 6. User flows

**Customer**
1. Logs in and sees **My requests**: only their company's tickets.
2. Clicks **New request** and enters a title, description, category and how severe the problem is.
3. The system sets an SLA deadline and calculates a priority score.
4. Chats with support on the ticket page.
5. When support marks the ticket resolved, the customer can close it or reopen it.

**Employee**
1. Logs in and lands on the **Dashboard**: the Top 10 most urgent requests first, then counts
   (unresolved, urgent, SLA breached, stale, unassigned) and each employee's workload.
2. Opens **Tickets**: *Assigned to me*, *All unresolved* or *All tickets*; sorts by priority,
   time created or customer tier (ascending or descending), and filters by status.
3. Opens a ticket and sees why it has its priority, the SLA countdown and the change history.
4. Takes the ticket, moves it through the workflow and adjusts severity if needed.
5. Chats with the customer. **AI triage** suggests severity and category (with *Apply severity*);
   **AI draft reply** puts a draft in the message box to edit before sending.

**Admin**
1. Has everything the employee has.
2. Assigns any ticket to any employee from the ticket page.
3. Creates tickets for any company (**New request**).
4. Manages staff on **Employees**: add, edit name, email and role, reset password, deactivate or
   reactivate. An admin cannot deactivate or demote their own account.

## 7. Data model

| Entity | Key fields | Notes |
|---|---|---|
| Company | name, tier | Tier (free / pro / enterprise) affects priority and SLA |
| User | username, password (hashed), role, company, is_active | Custom Django user. `company` is set for customers only |
| Ticket | title, description, company, created_by, assignee, category, severity, status, created_at, updated_at, first_response_at, resolved_at, sla_due_at, ai_suggestion | Priority is calculated when read, not stored |
| Message | ticket, author, author_type, body, created_at | Chat thread. The first employee reply sets `first_response_at` |
| TicketEvent | ticket, actor, type, from_value, to_value, created_at | Audit trail of every change |
| Token | key, user | DRF login token; created at login, deleted at logout |

**Relationships:** Company 1–N User (customers) · Company 1–N Ticket · User 1–N Ticket (as creator
and as assignee) · Ticket 1–N Message · Ticket 1–N TicketEvent · User 1–1 Token.

| Field | Values |
|---|---|
| Ticket.category | outage, bug, billing, account, question |
| Ticket.severity | critical, high, medium, low |
| Ticket.status | open, in_progress, waiting_customer, resolved, closed |
| User.role | admin, employee, customer |
| Company.tier | free, pro, enterprise |

## 8. Prioritisation

The score is recalculated every time a ticket is read, so tickets rise automatically as they age or
approach their deadline. The API returns the list of reasons, so employees can see why a ticket
ranks where it does. All rules live in `backend/tickets/priority.py`.

| Factor | Points |
|---|---|
| Severity | critical 50 · high 35 · medium 20 · low 5 |
| Customer tier | enterprise +20 · pro +10 · free 0 |
| Category | outage +15 · billing +10 · account +5 |
| Age (unresolved) | +2 per hour open, max +20 |
| SLA | breached +25 · due within 1 hour +15 |
| Urgent words | +10 if the text contains: down, outage, payment failed, can't log in, data loss, security, breach |

| Score | Level | How it looks |
|---|---|---|
| 80 or more | Urgent | Red label with a pulsing score, red row and left edge, Top 10 panel |
| 55–79 | High | Amber label and left edge |
| 30–54 | Medium | Yellow label and left edge |
| Under 30 | Low | Grey label |

**SLA (Service Level Agreement)** is the promised maximum time to resolve a ticket.
Deadline = time created + target.

| Severity | Standard | Enterprise |
|---|---|---|
| Critical | 4 h | 2 h |
| High | 8 h | 4 h |
| Medium | 24 h | 12 h |
| Low | 72 h | 36 h |

**Worked example:** "Payment failed for all EU customers", from Globex Bank (enterprise),
category billing, severity critical, open for 2 hours:
50 (critical) + 20 (enterprise) + 10 (billing) + 4 (age) + 25 (SLA breached; the target is 2 h)
+ 10 (the words "payment failed") = **119, Urgent**.

## 9. How urgent requests stand out
- The dashboard opens with **Top 10 most urgent requests**: unresolved tickets sorted by score.
- Urgent tickets have a red label with a pulsing score and a red row with a thick red left edge.
  High, medium and low tickets get amber, yellow and grey edges.
- The SLA column counts down, and overdue tickets show **Breached by …** in red.
- Tickets with no update for 24 hours get a **Stale** tag.
- The stats band counts urgent, SLA-breached, stale and unassigned tickets.
- Ticket lists default to priority order and can be re-sorted by time or customer tier.

## 10. Tracking unresolved requests

```
            ┌──────────── In progress ────────────┐
            │                ▲  │                  ▼
  Open ─────┼────────────────┼──┼─────────────▶ Resolved ──▶ Closed
            │                │  ▼                  ▲            │
            └──────── Waiting on customer ─────────┘            │
  ▲                                                             │
  └──────────────── reopen (new SLA window) ────────────────────┘
```

- **Unresolved** means Open, In progress or Waiting on customer. A ticket is finished only when Closed.
- The server enforces which status changes are allowed (`backend/tickets/workflow.py`); an invalid
  change returns **400**.
- Every status, assignment and severity change is saved as a `TicketEvent` (who, what, when) and
  shown in the ticket's history.
- Reopening clears the resolution time and starts a new SLA window.
- Stale detection (24 h without an update) and SLA breach flags bring forgotten tickets back to attention.
- The dashboard shows the unresolved count, the oldest unresolved age, each employee's workload and
  counts by status.

## 11. API endpoints

Base URL `/api/`. Every endpoint except login needs the header `Authorization: Token <token>`.

| Method | Path | Roles | Description |
|---|---|---|---|
| POST | `/api/login/` | Public | Username + password → token and user |
| POST | `/api/logout/` | All | Deletes the token |
| GET | `/api/me/` | All | Current user with role and company |
| GET | `/api/tickets/` | All (scoped) | List. Query: `status`, `unresolved=true`, `assignee=me`, `level`, `ordering` |
| POST | `/api/tickets/` | Customer, Admin | Create a ticket (SLA calculated) |
| GET | `/api/tickets/{id}/` | All (scoped) | Detail with priority reasons, SLA and allowed next statuses |
| PATCH | `/api/tickets/{id}/` | All (scoped, rules) | Update `status`, `severity`, `assignee_id` |
| GET / POST | `/api/tickets/{id}/messages/` | All (scoped) | Read / send chat messages |
| GET | `/api/tickets/{id}/events/` | Admin, Employee | Audit trail |
| POST | `/api/tickets/{id}/ai/triage/` | Admin, Employee | AI severity / category / urgency suggestion |
| POST | `/api/tickets/{id}/ai/draft-reply/` | Admin, Employee | AI-drafted reply |
| GET | `/api/dashboard/` | Admin, Employee | Top 10 urgent, counts, workload |
| GET | `/api/users/employees/` | Admin, Employee | Active staff (assign dropdown) |
| GET | `/api/companies/` | Admin | Companies (create-ticket form) |
| GET / POST | `/api/staff/` | Admin | List staff with open-ticket counts / add an employee or admin |
| GET / PATCH | `/api/staff/{id}/` | Admin | Edit name, email, role, password; deactivate or reactivate |

`ordering` accepts `priority`, `created_at` or `tier`; add `-` in front for descending.
The default is `-priority`.

**Examples**
```http
POST /api/login/
{"username": "priya", "password": "agent123"}
→ 200 {"token": "9f2c…", "user": {"id": 2, "username": "priya", "role": "employee", "company": null}}

GET /api/tickets/?assignee=me&ordering=-priority
→ 200 [{"id": 28, "title": "Payment failed for all EU customers", "company_name": "Globex Bank",
        "tier": "enterprise", "severity": "critical", "status": "in_progress",
        "priority": {"score": 119, "level": "URGENT", "reasons": ["Severity critical +50", "…"]},
        "sla": {"due_at": "…", "seconds_remaining": -1920, "breached": true}, "stale": false}]

PATCH /api/tickets/28/   {"status": "closed"}
→ 400 {"status": ["Cannot move ticket from 'in_progress' to 'closed'."]}

POST /api/tickets/28/ai/triage/
→ 200 {"severity": "critical", "category": "billing", "urgent": true,
       "reason": "Payments failing for many customers.", "source": "ai"}
```

## 12. Chat and AI
- Each ticket has a message thread between the customer and support staff, refreshed every 10 seconds.
- **AI triage:** Claude returns a structured result (severity, category, urgent, reason), checked
  against a schema. It's shown as a suggestion; an employee clicks *Apply severity* to accept it.
- **AI draft reply:** Claude drafts a short reply from the ticket and the conversation. It appears in
  the message box for the employee to edit before sending.
- **Fallback:** with no API key (or the placeholder key), or if the API fails or refuses, keyword
  rules and a template reply are used instead, labelled *rule-based*.
- **A person stays in control:** the AI never changes a ticket or messages a customer by itself.

## 13. Security and privacy
- Passwords are hashed by Django (PBKDF2). Token authentication; logout deletes the token.
- The browser stores only the login token. User details stay in memory and are reloaded from `/api/me/`.
- Role-based scoping on every query; another company's ticket returns 404.
- Staff are deactivated, not deleted. Deactivating someone or resetting their password signs them
  out immediately. Admins cannot deactivate or demote themselves. App roles never grant access to the
  Django admin site, and superusers cannot be edited through the app.
- Secrets (database password, Django secret key, Anthropic API key) live only in `backend/.env`,
  which git ignores. Debug mode is off by default, and the server refuses to start without a real
  secret key when debug is off.
- Demo logins are shown on the login page only in development mode. The seed command runs only in
  debug mode.
- CORS is limited to the frontend address. The Django ORM prevents SQL injection, and React escapes
  output.
- **Privacy (GDPR / CCPA):** only data needed for support is stored. Ticket text is sent to the AI
  provider only when an employee clicks an AI button.

## 14. Setup and running
**Prerequisites:** Python 3.11+, Node 20+, PostgreSQL.

1. Create a PostgreSQL database named `support_db` (for example in pgAdmin).
2. Backend:
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   copy .env.example .env            # macOS/Linux: cp .env.example .env
   # edit .env: set DB_USER and DB_PASSWORD; optionally a real ANTHROPIC_API_KEY
   python manage.py migrate
   python manage.py seed             # demo users, companies and 25 tickets (resets demo data)
   python manage.py runserver        # http://127.0.0.1:8000
   ```
3. Frontend, in a second terminal:
   ```bash
   cd frontend
   npm install
   npm run dev                       # open http://localhost:5173
   ```

**Environment variables (`backend/.env`)**

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django secret key (required when debug is off) |
| `DJANGO_DEBUG` | `true` for local development |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL connection |
| `ANTHROPIC_API_KEY` | Claude API key. Leave the placeholder to use the rule-based fallback |
| `AI_MODEL` | Claude model, default `claude-opus-5-5` |

**Regenerate the design document**
```bash
pip install -r documentation/requirements.txt
python documentation/build_docs.py    # the PDF needs Microsoft Word installed (docx2pdf)
```

## 15. Demo logins and test checklist

| Username | Password | Role |
|---|---|---|
| admin | admin123 | Admin |
| priya, sam, lee | agent123 | Employee |
| acme_user, acme_ops, globex_user, initech_user, umbrella_user, hooli_user | cust123 | Customer |

**Try this**
- Log in as `priya`: the dashboard shows the Top 10 urgent tickets, with breached SLAs in red.
- On **Tickets**, sort by priority, time or tier and filter by status.
- Open a ticket: read the priority reasons, move its status, chat, and try **AI triage** and **AI draft reply**.
- Log in as `acme_user`: only Acme tickets are visible. Create a request; it appears in the employee queue.
- Log in as `admin`: assign tickets to anyone and add an employee on **Employees**.

## 16. Future scope

### 16.1 AI customer care assistant (RAG)
Give customers an assistant that answers common questions instantly, using only an approved
customer care document, and hands over to a person when it can't help.
- **Knowledge base:** a customer care document (policies, how-to guides, troubleshooting) with an
  **FAQ** section, uploaded and edited by the admin.
- **Retrieval-augmented generation (RAG):** the document is split into passages and stored with
  embeddings (for example PostgreSQL + `pgvector`, so no extra database). For each question, the most
  relevant passages are retrieved and passed to Claude.
- **Behaviour:** greets the customer, gives short and simple answers, and cites the passage each
  answer comes from.
- **No hallucination:** the model answers only from the retrieved passages. If the match is too weak
  or the passages don't contain the answer, it says it doesn't know and offers to create a ticket.
- **Hand-off:** unanswered questions, or a request for a person, create a ticket with the
  conversation attached; normal priority scoring then applies.
- **Quality loop:** log each question, the passages found and the answer. Unanswered questions show
  where the FAQ needs new entries. Check accuracy on a fixed test set before each release.
- **Safety:** treat document and user text as data (prompt-injection guards), and remove personal
  data before sending text to the AI provider.

### 16.2 Authentication and security (JWT)
Today the app uses DRF tokens that never expire and are kept in the browser's localStorage.
- **JWT** with `djangorestframework-simplejwt`: a short-lived access token (5–15 min) plus a refresh
  token with rotation and a blacklist.
- Refresh token in an httpOnly, Secure, SameSite cookie; access token kept only in memory, so
  injected scripts (XSS) can't steal either token.
- Logout, password reset and deactivation revoke all of that user's refresh tokens.
- Login protection: rate limiting or lockout after failed attempts (DRF throttling or `django-axes`),
  and two-factor login for staff.
- Single sign-on (SAML / OIDC) for client companies and staff.
- Stronger password rules, HTTPS everywhere, HSTS, secure headers and a Content-Security-Policy.
- An audit log of logins and admin actions; secrets in a secret manager; dependency scanning
  (`pip-audit`, `npm audit`, Dependabot).

### 16.3 Scaling to thousands of requests
The current design favours clarity over volume: priority is calculated in Python for every ticket on
every list request, lists aren't paginated, and every open browser polls the API every 10 seconds.
- **Store the priority score** on the ticket, update it on every change, and refresh it with a
  scheduled job (for example every minute, for ageing and SLA). Sorting and the Top 10 then become
  indexed database queries.
- **Database indexes** on (status, company), (assignee, status), `sla_due_at` and the stored score.
- **Pagination** on every list (cursor pagination) and server-side search.
- **Caching:** calculate dashboard counts in SQL and cache them briefly (Redis, about 30 s).
- **Push instead of polling:** WebSockets or server-sent events (Django Channels + Redis), so
  clients receive only changes.
- **Background jobs** (Celery or RQ + Redis) for AI calls, notifications, email intake and score
  refreshes, so web requests stay fast.
- **Horizontal scaling:** stateless API servers (Gunicorn / Uvicorn workers) behind a load balancer,
  and the static frontend served from a CDN.
- **Database:** connection pooling (PgBouncer), a read replica for dashboards and reports, and
  archiving or partitioning of closed tickets.
- **Rate limiting** per user and per company (DRF throttling).
- **Monitoring and load testing:** error tracking (Sentry), metrics and alerts, and load tests
  (for example Locust) before each release.

### 16.4 Product and workflow
- Notifications and auto-escalation (email or Slack) when an SLA is close to breaching.
- Email and web-form intake that creates tickets automatically.
- Auto-assignment by workload or skill.
- Priority weights and SLA targets set by the admin, or per customer contract.
- Attachments (screenshots, logs) and internal notes that customers can't see.
- A customer satisfaction rating when a ticket is closed.
- Reports: resolution time, SLA compliance, volume by category, employee performance.
- Admin management of companies and customer users (today only staff are managed in the app).

### 16.5 AI enhancements
- Automatic triage of every new ticket when it's created, not only on request.
- Duplicate detection and incident grouping (for example many "service down" tickets at once).
- Summaries of long conversations when a ticket is handed over.
- Priority weights tuned from historical resolution data.

### 16.6 Privacy and compliance (US and EU)
- GDPR / CCPA tools: export or delete all of a customer's data.
- Data retention rules and regional hosting (EU / US data residency).
- Remove personal data before text is sent to the AI provider.

### 16.7 Engineering and delivery
- Docker / docker-compose for one-command setup and deployment.
- Swagger / OpenAPI documentation (`drf-spectacular`).
- Automated tests: backend unit tests for priority, workflow and permissions; frontend tests.
- CI pipeline (GitHub Actions): tests, lint and security scans on every push.
- Production setup: Gunicorn + Nginx, HTTPS, environment-specific settings, structured logging.

### 16.8 Suggested roadmap

| Phase | Focus | Items |
|---|---|---|
| 1 | Foundation | Automated tests + CI, Swagger, Docker, JWT authentication, login rate limiting |
| 2 | Scale | Stored priority score + indexes, pagination, background jobs, caching, WebSockets |
| 3 | AI assistant | Customer care document + FAQ, RAG assistant with the "I don't know" rule and hand-off, auto-triage |
| 4 | Operations | Notifications and escalation, email intake, auto-assignment, reports, compliance tools, SSO |
