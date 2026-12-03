"""Priority scoring and SLA rules. The single source of truth for prioritisation.

The score is computed on read, so tickets rise automatically as they age
or approach their SLA deadline.
"""

from datetime import timedelta

from django.utils import timezone

SEVERITY_POINTS = {"critical": 50, "high": 35, "medium": 20, "low": 5}
TIER_POINTS = {"enterprise": 20, "pro": 10, "free": 0}
CATEGORY_POINTS = {"outage": 15, "billing": 10, "account": 5}
URGENT_KEYWORDS = (
    "down", "outage", "payment failed", "can't log in", "cannot log in",
    "data loss", "security", "breach",
)
AGE_POINTS_PER_HOUR = 2
AGE_POINTS_MAX = 20
SLA_BREACHED_POINTS = 25
SLA_NEAR_POINTS = 15
KEYWORD_POINTS = 10

# Resolution targets in hours. Enterprise customers get half.
SLA_HOURS = {"critical": 4, "high": 8, "medium": 24, "low": 72}

LEVELS = ((80, "URGENT"), (55, "HIGH"), (30, "MEDIUM"), (0, "LOW"))
TIER_RANK = {"enterprise": 3, "pro": 2, "free": 1}
STALE_AFTER = timedelta(hours=24)


def sla_hours(severity, tier):
    hours = SLA_HOURS.get(severity, 24)
    return hours / 2 if tier == "enterprise" else hours


def compute_sla_due(created_at, severity, tier):
    return created_at + timedelta(hours=sla_hours(severity, tier))


def find_keywords(text):
    text = (text or "").lower()
    return [k for k in URGENT_KEYWORDS if k in text]


def level_for(score):
    for threshold, name in LEVELS:
        if score >= threshold:
            return name
    return "LOW"


def compute_priority(ticket, now=None):
    """Return {score, level, reasons[]} for a ticket."""
    now = now or timezone.now()
    tier = ticket.company.tier
    reasons = []

    score = SEVERITY_POINTS.get(ticket.severity, 0)
    reasons.append(f"Severity {ticket.severity} +{score}")

    tier_pts = TIER_POINTS.get(tier, 0)
    if tier_pts:
        score += tier_pts
        reasons.append(f"{tier.title()} customer +{tier_pts}")

    cat_pts = CATEGORY_POINTS.get(ticket.category, 0)
    if cat_pts:
        score += cat_pts
        reasons.append(f"Category {ticket.category} +{cat_pts}")

    if ticket.is_unresolved:
        hours_open = (now - ticket.created_at).total_seconds() / 3600
        age_pts = min(int(hours_open) * AGE_POINTS_PER_HOUR, AGE_POINTS_MAX)
        if age_pts:
            score += age_pts
            reasons.append(f"Open {int(hours_open)}h +{age_pts}")

        remaining = (ticket.sla_due_at - now).total_seconds()
        if remaining < 0:
            score += SLA_BREACHED_POINTS
            reasons.append(f"SLA breached +{SLA_BREACHED_POINTS}")
        elif remaining < 3600:
            score += SLA_NEAR_POINTS
            reasons.append(f"SLA due within 1h +{SLA_NEAR_POINTS}")

    keywords = find_keywords(f"{ticket.title} {ticket.description}")
    if keywords:
        score += KEYWORD_POINTS
        reasons.append(f"Urgent words ({', '.join(keywords)}) +{KEYWORD_POINTS}")

    return {"score": score, "level": level_for(score), "reasons": reasons}


def sla_info(ticket, now=None):
    """SLA state for the UI: seconds remaining (negative = breached)."""
    now = now or timezone.now()
    remaining = int((ticket.sla_due_at - now).total_seconds())
    return {
        "due_at": ticket.sla_due_at,
        "seconds_remaining": remaining,
        "breached": ticket.is_unresolved and remaining < 0,
    }


def is_stale(ticket, now=None):
    now = now or timezone.now()
    return ticket.is_unresolved and (now - ticket.updated_at) > STALE_AFTER
