"""AI assist: triage suggestion and reply drafting via the Claude API.

The AI only *suggests*; an employee decides. If no API key is configured or the
call fails, a rule-based fallback is returned (labelled source="rule-based").
"""

import logging
from typing import Literal

import anthropic
from django.conf import settings
from pydantic import BaseModel

from .priority import find_keywords

logger = logging.getLogger(__name__)


class TriageResult(BaseModel):
    severity: Literal["critical", "high", "medium", "low"]
    category: Literal["outage", "bug", "billing", "account", "question"]
    urgent: bool
    reason: str


TRIAGE_SYSTEM = (
    "You triage customer support requests for a B2B software company. "
    "Pick a severity (critical = service down / data loss / security / payments failing for many users; "
    "high = major feature broken, no workaround; medium = problem with workaround; low = question or cosmetic), "
    "a category, whether it is urgent, and give a one-sentence reason."
)

REPLY_SYSTEM = (
    "You are a helpful, professional customer support agent. Write a short reply (under 120 words) "
    "to the customer's latest message. Acknowledge the issue, say what happens next, and ask for any "
    "missing details. Do not promise specific fix times. Output only the reply text."
)


def _client():
    key = settings.ANTHROPIC_API_KEY
    if not key or key.startswith("your_"):  # empty or placeholder -> rule-based fallback
        return None
    return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


def _ticket_text(ticket):
    return (
        f"Company: {ticket.company.name} (tier: {ticket.company.tier})\n"
        f"Title: {ticket.title}\n"
        f"Description: {ticket.description}"
    )


def _rule_based_triage(ticket):
    keywords = find_keywords(f"{ticket.title} {ticket.description}")
    text = f"{ticket.title} {ticket.description}".lower()
    if any(k in text for k in ("down", "outage", "data loss", "security", "breach")):
        severity, category = "critical", "outage"
    elif "payment" in text or "invoice" in text or "charge" in text:
        severity, category = "high", "billing"
    elif "log in" in text or "login" in text or "password" in text:
        severity, category = "high", "account"
    elif "error" in text or "bug" in text or "broken" in text:
        severity, category = "medium", "bug"
    else:
        severity, category = "low", "question"
    return {
        "severity": severity,
        "category": category,
        "urgent": severity == "critical" or bool(keywords),
        "reason": f"Keyword rules matched: {', '.join(keywords) or 'none'}.",
        "source": "rule-based",
    }


def triage(ticket):
    client = _client()
    if client is None:
        return _rule_based_triage(ticket)
    try:
        response = client.messages.parse(
            model=settings.AI_MODEL,
            max_tokens=2048,
            system=TRIAGE_SYSTEM,
            output_config={"effort": "low"},
            output_format=TriageResult,
            messages=[{"role": "user", "content": _ticket_text(ticket)}],
        )
        if response.stop_reason == "refusal" or response.parsed_output is None:
            return _rule_based_triage(ticket)
        return {**response.parsed_output.model_dump(), "source": "ai"}
    except anthropic.APIError as exc:
        logger.warning("AI triage failed: %s", exc)
        return _rule_based_triage(ticket)


def _rule_based_reply(ticket):
    return (
        f"Hi, thanks for contacting us about \"{ticket.title}\". "
        "We have received your request and an engineer is looking into it now. "
        "Could you share any error messages, screenshots, and the time the issue started? "
        "We will update you here as soon as we know more."
    )


def draft_reply(ticket):
    client = _client()
    if client is None:
        return {"draft": _rule_based_reply(ticket), "source": "rule-based"}
    history = "\n".join(
        f"[{m.author_type}] {m.body}" for m in ticket.messages.all().order_by("created_at")
    )
    prompt = f"{_ticket_text(ticket)}\n\nConversation so far:\n{history or '(no messages yet)'}"
    try:
        response = client.messages.create(
            model=settings.AI_MODEL,
            max_tokens=2048,
            system=REPLY_SYSTEM,
            output_config={"effort": "low"},
            messages=[{"role": "user", "content": prompt}],
        )
        if response.stop_reason == "refusal":
            return {"draft": _rule_based_reply(ticket), "source": "rule-based"}
        text = "".join(b.text for b in response.content if b.type == "text").strip()
        return {"draft": text or _rule_based_reply(ticket), "source": "ai"}
    except anthropic.APIError as exc:
        logger.warning("AI draft failed: %s", exc)
        return {"draft": _rule_based_reply(ticket), "source": "rule-based"}
