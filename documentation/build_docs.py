"""Generate the Technical Design Document (DOCX + PDF) with diagrams.

Usage (from Project/):
    backend/.venv/Scripts/python.exe documentation/build_docs.py

Outputs into documentation/:
    Technical_Design_Document.docx, Technical_Design_Document.pdf,
    diagrams/er_diagram.png, diagrams/architecture.png, diagrams/ticket_lifecycle.png
"""

from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Inches, Pt, RGBColor  # noqa: E402

HERE = Path(__file__).resolve().parent
DIAGRAMS = HERE / "diagrams"
DOCX_PATH = HERE / "Technical_Design_Document.docx"
PDF_PATH = HERE / "Technical_Design_Document.pdf"

# ---------------------------------------------------------------- future scope content
# (title, intro paragraph, bullet list). Kept in sync with the README "Future scope" section.

FUTURE_SCOPE = [
    (
        "AI customer care assistant (RAG)",
        "Give customers an assistant that answers common questions instantly, using only an "
        "approved customer care document, and hands over to a human when it cannot help.",
        [
            "Knowledge base: a customer care document (policies, how-to guides, troubleshooting) "
            "with an FAQ section, uploaded and edited by the admin.",
            "Retrieval-augmented generation (RAG): the document is split into passages and stored "
            "with embeddings (e.g. PostgreSQL + pgvector, no extra database). For each question the "
            "most relevant passages are retrieved and passed to Claude.",
            "Behaviour: greets the customer, gives short and simple answers, and cites the passage "
            "each answer is based on.",
            "No hallucination: the model is instructed to answer only from the retrieved passages; "
            "if retrieval confidence is below a threshold or the passages do not contain the answer, "
            "it replies that it does not know and offers to create a ticket.",
            "Hand-off: unanswered questions, or a request for a person, create a ticket with the "
            "conversation attached; normal priority scoring then applies.",
            "Quality loop: log every question, retrieved passages and answer; unanswered questions "
            "show where the FAQ needs new entries. Evaluate accuracy on a fixed test set before releases.",
            "Safety: treat document and user text as data (prompt-injection guards), and remove "
            "personal data before sending text to the AI provider.",
        ],
    ),
    (
        "Authentication and security (JWT)",
        "Today the app uses DRF tokens that do not expire and are kept in the browser's "
        "localStorage. The next step is short-lived JWTs and stronger account protection.",
        [
            "JWT with djangorestframework-simplejwt: short-lived access token (5-15 min) plus a "
            "refresh token with rotation and a blacklist.",
            "Refresh token in an httpOnly, Secure, SameSite cookie; access token kept only in memory, "
            "so scripts injected into the page (XSS) cannot read either token.",
            "Logout, password reset and deactivation blacklist all refresh tokens of that user.",
            "Login protection: rate limiting / lockout after failed attempts (DRF throttling or "
            "django-axes) and two-factor authentication for staff.",
            "Single sign-on (SAML / OIDC) for client companies and staff.",
            "Stronger password rules (re-enable common and numeric password validators).",
            "HTTPS everywhere, HSTS, secure headers and a Content-Security-Policy.",
            "Audit log of logins and admin actions (employee changes, reassignments).",
            "Secrets in a secret manager; dependency scanning (pip-audit, npm audit, Dependabot).",
        ],
    ),
    (
        "Scaling to thousands of requests",
        "The current design is optimised for clarity, not volume: priority is computed in Python "
        "for every ticket on every list request, lists are not paginated, and every open browser "
        "polls the API every 10 seconds. These are the changes for high load:",
        [
            "Store the priority score: save priority_score and level on the ticket, update them on "
            "every change and refresh them with a scheduled job (e.g. every minute, for ageing and SLA). "
            "Sorting and the Top 10 then become indexed database queries.",
            "Database indexes on (status, company), (assignee, status), sla_due_at and priority_score.",
            "Pagination on all lists (cursor pagination) and server-side search.",
            "Dashboard counts calculated in SQL and cached for a short time (Redis, ~30 s).",
            "Replace 10-second polling with WebSockets or server-sent events (Django Channels + Redis), "
            "so clients receive only changes.",
            "Background job queue (Celery or RQ + Redis) for AI calls, notifications, e-mail intake "
            "and score refreshes, so web requests stay fast.",
            "Horizontal scaling: stateless API servers (Gunicorn/Uvicorn workers) behind a load "
            "balancer; static frontend served from a CDN.",
            "Database: connection pooling (PgBouncer), a read replica for dashboards and reports, "
            "and archiving or partitioning of closed tickets.",
            "API rate limiting per user and per company (DRF throttling).",
            "Monitoring and load testing: error tracking (Sentry), metrics and alerts, and load tests "
            "(e.g. Locust) before each release.",
        ],
    ),
    (
        "Product and workflow",
        "",
        [
            "Notifications and auto-escalation (e-mail / Slack) when an SLA is close to breaching.",
            "E-mail and web-form intake that creates tickets automatically.",
            "Auto-assignment by workload or skill.",
            "Priority weights and SLA targets configurable by the admin, or per customer contract.",
            "Attachments (screenshots, logs) and internal staff-only notes on tickets.",
            "Customer satisfaction rating when a ticket is closed.",
            "Reports: resolution time, SLA compliance, volume by category, employee performance.",
            "Admin management of companies and customer users (today only staff are managed in the app).",
        ],
    ),
    (
        "AI enhancements",
        "",
        [
            "Automatic triage of every new ticket when it is created, not only on request.",
            "Duplicate detection and incident grouping (many 'service down' tickets at once).",
            "Summaries of long conversations when a ticket is handed over.",
            "Priority weights tuned from historical resolution data.",
        ],
    ),
    (
        "Privacy and compliance (US and EU)",
        "",
        [
            "GDPR / CCPA tools: export and delete all data of a customer.",
            "Data retention rules; regional hosting (EU / US data residency).",
            "Redaction of personal data before text is sent to the AI provider.",
        ],
    ),
    (
        "Engineering and delivery",
        "",
        [
            "Docker / docker-compose for one-command setup and deployment.",
            "Swagger / OpenAPI documentation (drf-spectacular).",
            "Automated tests: backend unit tests for priority, workflow and permissions; frontend tests.",
            "CI pipeline (GitHub Actions): tests, lint and security scans on every push.",
            "Production setup: Gunicorn + Nginx, HTTPS, environment-specific settings, structured logging.",
        ],
    ),
]

ROADMAP = [
    ["1", "Foundation", "Automated tests + CI, Swagger, Docker, JWT authentication, login rate limiting"],
    ["2", "Scale", "Stored priority score + indexes, pagination, background jobs, caching, WebSockets"],
    ["3", "AI assistant", "Customer care document + FAQ, RAG assistant with 'I don't know' rule and hand-off, auto-triage"],
    ["4", "Operations", "Notifications/escalation, e-mail intake, auto-assignment, reports, compliance tools, SSO"],
]


# ---------------------------------------------------------------- diagrams

ENTITIES = {
    "Company": (0.3, 6.2, ["PK id", "name (unique)", "tier: free|pro|enterprise", "created_at"]),
    "User": (0.3, 1.2, ["PK id", "username, password (hashed)", "first_name, last_name, email",
                        "role: admin|employee|customer", "FK company_id (nullable)", "is_active"]),
    "Ticket": (5.0, 3.0, ["PK id", "title, description", "FK company_id", "FK created_by_id",
                          "FK assignee_id (nullable)", "category, severity, status",
                          "created_at, updated_at", "first_response_at, resolved_at",
                          "sla_due_at", "ai_suggestion (JSON)"]),
    "Message": (10.0, 6.2, ["PK id", "FK ticket_id", "FK author_id (nullable)",
                            "author_type: employee|customer|ai", "body", "created_at"]),
    "TicketEvent": (10.0, 0.6, ["PK id", "FK ticket_id", "FK actor_id",
                                "type: created|status_changed|", "   assigned|severity_changed",
                                "from_value, to_value", "created_at"]),
    "Token (DRF)": (0.3, -1.6, ["PK key", "FK user_id (1:1)", "created"]),
}
BOX_W = 3.6
LINE_H = 0.32


def _box_geom(name):
    x, y, fields = ENTITIES[name]
    h = (len(fields) + 1) * LINE_H + 0.2
    return x, y, BOX_W, h


def draw_er():
    fig, ax = plt.subplots(figsize=(14, 9.5))
    ax.set_xlim(-0.2, 14)
    ax.set_ylim(-2.2, 9)
    ax.axis("off")

    for name, (x, y, fields) in ENTITIES.items():
        _, _, w, h = _box_geom(name)
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02",
                                    fc="#f4f6ff", ec="#3355ff", lw=1.5))
        ax.add_patch(FancyBboxPatch((x, y + h - LINE_H - 0.1), w, LINE_H + 0.1,
                                    boxstyle="round,pad=0.02", fc="#3355ff", ec="#3355ff"))
        ax.text(x + w / 2, y + h - LINE_H / 2 - 0.05, name, ha="center", va="center",
                color="white", fontsize=11, weight="bold")
        for i, f in enumerate(fields):
            ax.text(x + 0.12, y + h - LINE_H * (i + 1.6) - 0.05, f, fontsize=8.8,
                    family="monospace", va="center")

    def anchor(name, side):
        x, y, w, h = _box_geom(name)
        return {"l": (x, y + h / 2), "r": (x + w, y + h / 2),
                "t": (x + w / 2, y + h), "b": (x + w / 2, y)}[side]

    rels = [
        ("Company", "b", "User", "t", "1 : N  employs (customers)"),
        ("Company", "r", "Ticket", "l", "1 : N  raises"),
        ("User", "r", "Ticket", "l", "1 : N  created_by / assignee"),
        ("Ticket", "r", "Message", "l", "1 : N  chat"),
        ("Ticket", "r", "TicketEvent", "l", "1 : N  audit trail"),
        ("User", "b", "Token (DRF)", "t", "1 : 1  auth token"),
    ]
    for a, sa, b, sb, label in rels:
        p1, p2 = anchor(a, sa), anchor(b, sb)
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=14,
                                     color="#444", lw=1.2))
        mx, my = p1[0] + (p2[0] - p1[0]) * 0.4, p1[1] + (p2[1] - p1[1]) * 0.4
        ax.text(mx, my + 0.15, label, fontsize=8.5, ha="center", color="#222",
                bbox=dict(fc="white", ec="none", pad=1))

    ax.set_title("Entity Relationship Diagram", fontsize=14, weight="bold")
    out = DIAGRAMS / "er_diagram.png"
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return out


def _node(ax, x, y, w, h, text, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=fc, ec="#333", lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9.5)


def _arrow(ax, p1, p2, label="", both=False):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="<|-|>" if both else "-|>",
                                 mutation_scale=14, color="#333", lw=1.2))
    if label:
        ax.text((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2 + 0.18, label, ha="center", fontsize=8.5,
                bbox=dict(fc="white", ec="none", pad=1))


def draw_architecture():
    fig, ax = plt.subplots(figsize=(13, 4.8))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 5)
    ax.axis("off")
    _node(ax, 0.2, 2.0, 2.2, 1.2, "Browser\n(customer / employee\n/ admin)", "#fff7e0")
    _node(ax, 3.4, 2.0, 2.6, 1.2, "React SPA (Vite)\nLogin · Dashboard\nTickets · Chat", "#e5ecff")
    _node(ax, 7.0, 2.0, 2.8, 1.2, "Django REST API\nToken auth · role scoping\npriority · workflow", "#e3f7e9")
    _node(ax, 10.6, 3.3, 2.2, 1.1, "PostgreSQL", "#f1e6ff")
    _node(ax, 10.6, 0.6, 2.2, 1.1, "Claude API\n(claude-opus-5-5)", "#fde8e9")
    _arrow(ax, (2.4, 2.6), (3.4, 2.6), "HTTPS", both=True)
    _arrow(ax, (6.0, 2.6), (7.0, 2.6), "JSON /api/*", both=True)
    _arrow(ax, (9.8, 2.9), (10.6, 3.8), "ORM", both=True)
    _arrow(ax, (9.8, 2.3), (10.6, 1.2), "triage / draft\n(optional)", both=True)
    ax.set_title("System Architecture", fontsize=13, weight="bold")
    out = DIAGRAMS / "architecture.png"
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return out


def draw_lifecycle():
    fig, ax = plt.subplots(figsize=(13, 5))
    ax.set_xlim(0, 13)
    ax.set_ylim(-1.0, 5.2)
    ax.axis("off")
    pos = {
        "Open": (0.3, 2.2), "In progress": (3.3, 3.6), "Waiting on\ncustomer": (3.3, 0.6),
        "Resolved": (7.0, 2.2), "Closed": (10.4, 2.2),
    }
    colors = {"Open": "#e5ecff", "In progress": "#fff2dd", "Waiting on\ncustomer": "#f1e6ff",
              "Resolved": "#e3f7e9", "Closed": "#eceef2"}
    w, h = 2.2, 1.0
    for name, (x, y) in pos.items():
        _node(ax, x, y, w, h, name, colors[name])

    def c(name, dx=0.5, dy=0.5):
        x, y = pos[name]
        return (x + w * dx, y + h * dy)

    _arrow(ax, c("Open", 1, 0.8), c("In progress", 0, 0.5), "employee picks up")
    _arrow(ax, c("Open", 1, 0.2), c("Waiting on\ncustomer", 0, 0.5), "needs info")
    _arrow(ax, c("In progress", 0.5, 0), c("Waiting on\ncustomer", 0.5, 1), both=True)
    _arrow(ax, c("In progress", 1, 0.5), c("Resolved", 0.3, 1), "fixed")
    _arrow(ax, c("Waiting on\ncustomer", 1, 0.5), c("Resolved", 0.3, 0))
    _arrow(ax, c("Open", 1, 0.5), c("Resolved", 0, 0.5))
    ax.text(5.9, 2.85, "quick fix", fontsize=8.5, ha="center")
    _arrow(ax, c("Resolved", 1, 0.5), c("Closed", 0, 0.5), "customer/staff confirms")
    ax.annotate("", xy=c("Open", 0.5, 0), xytext=c("Closed", 0.5, 0),
                arrowprops=dict(arrowstyle="-|>", color="#a3121b", lw=1.2,
                                connectionstyle="arc3,rad=-0.35"))
    ax.text(6.4, -0.75, "reopen (new SLA window)", color="#a3121b", fontsize=9, ha="center")
    ax.set_title("Ticket Lifecycle (unresolved = Open, In progress, Waiting on customer)",
                 fontsize=12, weight="bold")
    out = DIAGRAMS / "ticket_lifecycle.png"
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return out


# ---------------------------------------------------------------- docx helpers

def shade(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def table(doc, header, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        cell = t.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(h)
        run.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(cell, "3355FF")
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cells[i].text = str(v)
    for row in t.rows:
        for i, cell in enumerate(row.cells):
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(9)
            if widths:
                cell.width = Inches(widths[i])
    doc.add_paragraph()
    return t


def bullets(doc, items):
    for it in items:
        doc.add_paragraph(it, style="List Bullet")


def code(doc, text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(9)
    p.paragraph_format.left_indent = Inches(0.3)


# ---------------------------------------------------------------- document

def build_docx(er, arch, life):
    doc = Document()
    styles = doc.styles
    styles["Normal"].font.name = "Calibri"
    styles["Normal"].font.size = Pt(10.5)

    # Title page
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("\n\n\nSmart Customer Support")
    r.bold = True
    r.font.size = Pt(28)
    r.font.color.rgb = RGBColor(0x33, 0x55, 0xFF)
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.add_run("Technical Design Document").font.size = Pt(16)
    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.add_run(f"\nVersion 1.0 · {date.today():%d %B %Y}\n"
                 "Repository: github.com/roshinsthomas/smart-customer-support").font.size = Pt(10)
    doc.add_page_break()

    # 1
    doc.add_heading("1. Overview", level=1)
    doc.add_paragraph(
        "Smart Customer Support is a web application that helps a support team manage incoming "
        "customer requests (tickets). It answers three questions: which request should be handled "
        "first, how urgent requests stand out, and how unresolved requests are tracked until they "
        "are closed. Each ticket has a chat between the customer and the support employee, with "
        "optional AI assistance (Claude) for triage and reply drafting."
    )
    doc.add_heading("1.1 Problem statement", level=2)
    bullets(doc, [
        "Many requests arrive at once; some are urgent (outages, failed payments, security).",
        "Employees need a clear, explainable order of work rather than first-come-first-served.",
        "Unresolved requests must not be forgotten; every change must be traceable.",
    ])
    doc.add_heading("1.2 Goals", level=2)
    bullets(doc, [
        "Automatic, explainable priority score for every ticket.",
        "Urgent tickets visually highlighted and pinned at the top (Top 10 on the dashboard).",
        "Status workflow, SLA deadlines, stale detection and a full audit trail.",
        "Role-based access: admin, employee, customer (company user).",
        "Per-ticket chat with AI-suggested triage and reply drafts (human stays in control).",
    ])

    # 2
    doc.add_heading("2. Scope & assumptions", level=1)
    bullets(doc, [
        "In scope: login, roles, ticket CRUD, priority, SLA, workflow, chat, AI assist, dashboard.",
        "Test data (users, companies, tickets, messages) is hardcoded in a seed command.",
        "Single support team; one company per customer user; English only.",
        "Chat refreshes by polling every 10 seconds (no websockets).",
        "AI is optional: without an API key a rule-based fallback is used.",
    ])

    # 3
    doc.add_heading("3. Technology stack", level=1)
    table(doc, ["Layer", "Technology", "Why"], [
        ["Frontend", "React 19, Vite, React Router, Axios", "Fast dev server, simple SPA routing, one HTTP client with auth interceptor"],
        ["Backend", "Django 5, Django REST Framework", "Batteries-included auth, ORM, admin, rapid APIs"],
        ["Database", "PostgreSQL", "Reliable relational DB, JSON fields, production ready"],
        ["Auth", "DRF Token authentication", "Simple stateless token per user for the SPA"],
        ["AI", "Anthropic Python SDK, model claude-opus-5-5", "Structured triage output and reply drafting"],
        ["Config", "python-dotenv (.env)", "Secrets kept out of source control"],
        ["Tooling", "Git, venv, npm, oxlint", "Reproducible environments"],
    ], widths=[1.1, 2.4, 3.0])

    # 4
    doc.add_heading("4. System architecture", level=1)
    doc.add_picture(str(arch), width=Inches(6.5))
    doc.add_paragraph(
        "The React SPA talks to the Django REST API over JSON. The API enforces authentication and "
        "role-based scoping on every request, computes priority on read, persists data in "
        "PostgreSQL, and optionally calls the Claude API for AI suggestions."
    )
    doc.add_heading("4.1 Project structure", level=2)
    code(doc, """Project/
  backend/            Django project 'support'
    accounts/         User (custom), Company, login/me/employees
    tickets/          Ticket, Message, TicketEvent, priority.py, workflow.py, ai.py,
                      views.py, management/commands/seed.py
  frontend/           React app (src/pages, src/components.jsx, src/api.js)
  documentation/      README, this document, build_docs.py, diagrams/
  CLAUDE.md           AI-assistant project guide""")

    # 5
    doc.add_heading("5. Users, roles & permissions", level=1)
    table(doc, ["Role", "Who", "Main capabilities"], [
        ["Admin", "Support manager", "Sees all tickets; assigns/reassigns; changes status & severity; creates tickets for any company; adds, edits and deactivates employees; dashboard"],
        ["Employee", "Support agent", "Sees all tickets; 'My tickets' with sorting; takes tickets; changes status & severity; chats; AI triage & drafts; dashboard"],
        ["Customer", "User of a client company", "Creates requests; sees only own company's tickets; chats; closes or reopens resolved tickets"],
    ], widths=[1.0, 1.5, 4.0])
    table(doc, ["Action", "Admin", "Employee", "Customer"], [
        ["Login / view own profile", "✔", "✔", "✔"],
        ["View tickets", "All", "All", "Own company only"],
        ["Create ticket", "✔ (any company)", "✘", "✔ (own company)"],
        ["Change status", "✔ (workflow)", "✔ (workflow)", "Close / reopen only"],
        ["Change severity", "✔", "✔", "✘"],
        ["Assign ticket", "Anyone", "Self only", "✘"],
        ["Chat on ticket", "✔", "✔", "✔"],
        ["AI triage / draft reply", "✔", "✔", "✘"],
        ["Audit history, dashboard", "✔", "✔", "✘"],
        ["Add / edit / deactivate employees", "✔", "✘", "✘"],
    ], widths=[2.4, 1.3, 1.3, 1.5])
    doc.add_paragraph(
        "Enforcement: every ticket query goes through a single scoping function; a customer "
        "requesting another company's ticket receives 404 (existence is not revealed). "
        "Staff-only endpoints use a DRF permission class."
    )

    # 6
    doc.add_heading("6. Data model", level=1)
    doc.add_picture(str(er), width=Inches(6.5))
    doc.add_heading("6.1 Data dictionary", level=2)
    table(doc, ["Entity", "Key fields", "Notes"], [
        ["Company", "name, tier", "Tier (free/pro/enterprise) affects priority and SLA"],
        ["User", "username, password, role, company", "Custom Django user (AbstractUser). company required for customers"],
        ["Ticket", "title, description, category, severity, status, assignee, sla_due_at", "Priority is computed, not stored. ai_suggestion stores last AI triage"],
        ["Message", "ticket, author, author_type, body", "Chat thread; first employee reply sets first_response_at"],
        ["TicketEvent", "ticket, actor, type, from_value, to_value", "Immutable audit trail of every change"],
        ["Token", "key, user", "DRF auth token, created on login, deleted on logout"],
    ], widths=[1.1, 2.6, 2.8])
    table(doc, ["Enum", "Values"], [
        ["Ticket.category", "outage, bug, billing, account, question"],
        ["Ticket.severity", "critical, high, medium, low"],
        ["Ticket.status", "open, in_progress, waiting_customer, resolved, closed"],
        ["User.role", "admin, employee, customer"],
        ["Company.tier", "free, pro, enterprise"],
    ], widths=[1.8, 4.7])

    # 7
    doc.add_heading("7. Prioritisation", level=1)
    doc.add_paragraph(
        "Each ticket gets a numeric priority score computed on every read, so tickets automatically "
        "rise as they age or approach their SLA deadline. The score is the sum of the factors "
        "below, and the API returns the list of reasons so employees can see why a ticket is ranked "
        "where it is."
    )
    table(doc, ["Factor", "Points"], [
        ["Severity", "critical 50 · high 35 · medium 20 · low 5"],
        ["Customer tier", "enterprise +20 · pro +10 · free 0"],
        ["Category", "outage +15 · billing +10 · account +5"],
        ["Age (unresolved)", "+2 per hour open, max +20"],
        ["SLA", "breached +25 · due within 1 hour +15"],
        ["Urgent keywords", "+10 if text contains: down, outage, payment failed, can't log in, data loss, security, breach"],
    ], widths=[1.8, 4.7])
    table(doc, ["Score", "Level", "Display"], [
        ["≥ 80", "URGENT", "Red pulsing badge, red row highlight, Top 10 panel"],
        ["55 – 79", "HIGH", "Orange badge and row marker"],
        ["30 – 54", "MEDIUM", "Yellow badge"],
        ["< 30", "LOW", "Grey badge"],
    ], widths=[1.0, 1.2, 4.3])
    doc.add_heading("7.1 SLA (Service Level Agreement)", level=2)
    doc.add_paragraph("The SLA is the promised maximum time to resolve a ticket. Deadline = created_at + target.")
    table(doc, ["Severity", "Standard target", "Enterprise target"], [
        ["Critical", "4 h", "2 h"], ["High", "8 h", "4 h"],
        ["Medium", "24 h", "12 h"], ["Low", "72 h", "36 h"],
    ], widths=[1.8, 2.2, 2.2])
    doc.add_heading("7.2 Worked example", level=2)
    doc.add_paragraph(
        "'Payment failed for all EU customers' — Globex Bank (enterprise), billing, critical, "
        "open 2 hours: severity 50 + enterprise 20 + billing 10 + age 4 + SLA breached 25 (2h target) "
        "+ keyword 'payment failed' 10 = 119 → URGENT."
    )

    # 8
    doc.add_heading("8. How urgent requests stand out", level=1)
    bullets(doc, [
        "Dashboard opens with a 'Top 10 most urgent requests' table (unresolved, sorted by score).",
        "URGENT badge is red and pulsing; urgent rows have a red background and left border.",
        "SLA column shows a live countdown; overdue tickets show a red 'BREACHED' tag.",
        "Tickets with no update for 24 hours show a 'STALE' tag.",
        "Stat cards show counts of urgent, SLA-breached, stale and unassigned tickets.",
        "Ticket lists default to priority order; employees can re-sort by time or customer tier.",
    ])

    # 9
    doc.add_heading("9. Tracking unresolved requests", level=1)
    doc.add_picture(str(life), width=Inches(6.5))
    bullets(doc, [
        "Unresolved = Open, In progress or Waiting on customer. Only Closed ends tracking.",
        "Allowed transitions are enforced server-side; invalid moves return HTTP 400.",
        "Every status, assignment and severity change is recorded in TicketEvent (who, what, when).",
        "Reopening gives the ticket a new SLA window; resolved_at is cleared.",
        "Stale detection (no update in 24 h) and SLA breach flags surface forgotten tickets.",
        "Dashboard: unresolved count, oldest unresolved age, per-employee workload, counts by status.",
        "'My tickets' view lets each employee see and sort the tickets assigned to them.",
    ])

    # 10
    doc.add_heading("10. API endpoints", level=1)
    doc.add_paragraph("Base URL: /api/. All endpoints except login require header 'Authorization: Token <token>'.")
    table(doc, ["Method", "Path", "Roles", "Description"], [
        ["POST", "/api/login/", "Public", "Username + password → token and user"],
        ["POST", "/api/logout/", "All", "Deletes the token"],
        ["GET", "/api/me/", "All", "Current user with role and company"],
        ["GET", "/api/tickets/", "All (scoped)", "List. Query: status, unresolved=true, assignee=me, level, ordering"],
        ["POST", "/api/tickets/", "Customer, Admin", "Create ticket (SLA computed)"],
        ["GET", "/api/tickets/{id}/", "All (scoped)", "Detail incl. priority reasons, SLA, allowed next statuses"],
        ["PATCH", "/api/tickets/{id}/", "All (scoped, rules)", "Update status / severity / assignee_id"],
        ["GET", "/api/tickets/{id}/messages/", "All (scoped)", "Chat messages"],
        ["POST", "/api/tickets/{id}/messages/", "All (scoped)", "Send chat message"],
        ["GET", "/api/tickets/{id}/events/", "Admin, Employee", "Audit trail"],
        ["POST", "/api/tickets/{id}/ai/triage/", "Admin, Employee", "AI severity/category/urgency suggestion"],
        ["POST", "/api/tickets/{id}/ai/draft-reply/", "Admin, Employee", "AI-drafted reply text"],
        ["GET", "/api/dashboard/", "Admin, Employee", "Top 10 urgent, counts, workload"],
        ["GET", "/api/users/employees/", "Admin, Employee", "Support staff (assign dropdown)"],
        ["GET", "/api/companies/", "Admin", "Companies (create-ticket form)"],
        ["GET", "/api/staff/", "Admin", "All support staff with open-ticket counts"],
        ["POST", "/api/staff/", "Admin", "Add employee or admin (username, name, email, role, password)"],
        ["GET/PATCH", "/api/staff/{id}/", "Admin", "Edit name/email/role, reset password, deactivate/reactivate"],
    ], widths=[0.6, 2.2, 1.3, 2.4])
    doc.add_paragraph("ordering values: priority, created_at, tier (prefix '-' for descending; default -priority).")
    doc.add_heading("10.1 Examples", level=2)
    code(doc, """POST /api/login/
{"username": "priya", "password": "agent123"}
→ 200 {"token": "9f2c…", "user": {"id": 2, "username": "priya", "role": "employee", "company": null}}

GET /api/tickets/?assignee=me&ordering=-priority
→ 200 [{"id": 2, "title": "Payment failed for all EU customers", "company_name": "Globex Bank",
        "tier": "enterprise", "severity": "critical", "status": "in_progress",
        "priority": {"score": 119, "level": "URGENT", "reasons": ["Severity critical +50", …]},
        "sla": {"due_at": "…", "seconds_remaining": -3600, "breached": true}, "stale": false, …}]

PATCH /api/tickets/2/   {"status": "closed"}
→ 400 {"status": ["Cannot move ticket from 'in_progress' to 'closed'."]}

POST /api/tickets/2/ai/triage/
→ 200 {"severity": "critical", "category": "billing", "urgent": true,
       "reason": "Payments failing for many customers.", "source": "ai"}""")

    # 11
    doc.add_heading("11. Chat & AI integration", level=1)
    bullets(doc, [
        "Each ticket has a message thread between the customer and support staff (polling every 10 s).",
        "AI triage: Claude returns a structured result (severity, category, urgent, reason) validated "
        "with a Pydantic schema. Shown as a suggestion; an employee clicks 'Apply'.",
        "AI draft reply: Claude drafts a short reply from the ticket and conversation; it is placed in "
        "the message box for the employee to edit before sending.",
        "Fallback: if no API key is configured or the API fails/refuses, keyword rules and a template "
        "reply are returned (marked 'rule-based'), so the feature never breaks.",
        "Human-in-the-loop: AI never changes data or messages the customer on its own.",
    ])

    # 12
    doc.add_heading("12. Security & privacy", level=1)
    bullets(doc, [
        "Passwords hashed by Django (PBKDF2). Token authentication; logout deletes the token.",
        "Staff are deactivated, not deleted: they cannot sign in, their token is revoked at once, and ticket history keeps their name. An admin cannot deactivate or demote themselves.",
        "The browser stores only the auth token; user details are kept in memory and re-fetched from /api/me/.",
        "Role-based scoping on every query; cross-company access returns 404.",
        "Secrets (DB password, Django secret key, Anthropic API key) only in backend/.env, git-ignored.",
        "CORS restricted to the frontend origin. Django ORM prevents SQL injection; React escapes output.",
        "Audit trail of all ticket changes supports accountability.",
        "Privacy (GDPR / CCPA): store only data needed for support; ticket text sent to the AI provider "
        "only when an employee clicks an AI button; data-export and deletion requests can be handled "
        "via admin. Production would add data retention rules and regional hosting.",
    ])

    # 13
    doc.add_heading("13. Setup, testing & demo", level=1)
    code(doc, """# backend
cd backend && python -m venv .venv && .venv\\Scripts\\activate
pip install -r requirements.txt
copy .env.example .env      # set DB_USER / DB_PASSWORD (and ANTHROPIC_API_KEY)
python manage.py migrate && python manage.py seed && python manage.py runserver
# frontend
cd frontend && npm install && npm run dev   # http://localhost:5173""")
    table(doc, ["Username", "Password", "Role"], [
        ["admin", "admin123", "Admin"],
        ["priya / sam / lee", "agent123", "Employee"],
        ["acme_user, acme_ops, globex_user, initech_user, umbrella_user, hooli_user", "cust123", "Customer"],
    ], widths=[3.6, 1.2, 1.4])
    doc.add_paragraph("Demo checks:")
    bullets(doc, [
        "Employee dashboard shows the Top 10 urgent tickets, with breached SLAs highlighted.",
        "My tickets: sort by priority, time or tier; filter by status.",
        "Customer sees only their company's tickets; another company's ticket ID returns 404.",
        "Invalid status transition is rejected (400); valid changes appear in History.",
        "AI triage / draft reply work with a key, and fall back to rules without one.",
    ])

    # 14
    doc.add_heading("14. Future scope", level=1)
    doc.add_paragraph(
        "The current version is a working foundation. The items below are grouped by theme; "
        "section 14.8 suggests an order for delivering them."
    )
    for i, (title, intro, items) in enumerate(FUTURE_SCOPE, start=1):
        doc.add_heading(f"14.{i} {title}", level=2)
        if intro:
            doc.add_paragraph(intro)
        bullets(doc, items)
    doc.add_heading(f"14.{len(FUTURE_SCOPE) + 1} Suggested roadmap", level=2)
    table(doc, ["Phase", "Focus", "Items"], ROADMAP, widths=[0.9, 1.6, 4.0])

    doc.save(DOCX_PATH)
    return DOCX_PATH


def main():
    DIAGRAMS.mkdir(exist_ok=True)
    er, arch, life = draw_er(), draw_architecture(), draw_lifecycle()
    docx_path = build_docx(er, arch, life)
    print(f"Wrote {docx_path}")
    try:
        from docx2pdf import convert
        convert(str(docx_path), str(PDF_PATH))
        print(f"Wrote {PDF_PATH}")
    except Exception as exc:  # Word not installed etc.
        print(f"PDF conversion skipped ({exc}). Open the .docx and 'Save as PDF'.")


if __name__ == "__main__":
    main()
