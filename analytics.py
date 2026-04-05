"""
analytics.py — SLA metrics, customer satisfaction, escalation rates, and
weekly support reporting for the Blink Technical Support Analytics Toolkit.
"""

from __future__ import annotations

from collections import Counter
from typing import List

from knowledge_base import compute_self_service_rate, identify_knowledge_gaps
from models import KnowledgeArticle, Platform, Priority, SupportTicket


# ---------------------------------------------------------------------------
# SLA metrics
# ---------------------------------------------------------------------------

def compute_sla_metrics(tickets: List[SupportTicket]) -> dict:
    """Compute SLA breach statistics across all tickets.

    Returns a dict with keys:
        total_tickets, breached_count, breach_rate,
        by_priority (dict of priority.value -> breach count),
        avg_resolution_hours (float or None),
        resolved_count
    """
    if not tickets:
        return {
            "total_tickets": 0,
            "breached_count": 0,
            "breach_rate": 0.0,
            "by_priority": {p.value: 0 for p in Priority},
            "avg_resolution_hours": None,
            "resolved_count": 0,
        }

    breached = [t for t in tickets if t.sla_breached]
    breach_rate = len(breached) / len(tickets)

    by_priority: dict[str, int] = {p.value: 0 for p in Priority}
    for t in breached:
        by_priority[t.priority.value] += 1

    resolved = [t for t in tickets if t.resolution_hours is not None]
    avg_resolution = (
        sum(t.resolution_hours for t in resolved) / len(resolved)
        if resolved
        else None
    )

    return {
        "total_tickets": len(tickets),
        "breached_count": len(breached),
        "breach_rate": breach_rate,
        "by_priority": by_priority,
        "avg_resolution_hours": avg_resolution,
        "resolved_count": len(resolved),
    }


# ---------------------------------------------------------------------------
# Customer satisfaction
# ---------------------------------------------------------------------------

def compute_customer_satisfaction(tickets: List[SupportTicket]) -> dict:
    """Compute CSAT metrics from tickets with satisfaction scores.

    Returns a dict with keys:
        rated_count, avg_score (float or None),
        score_distribution (dict 1-5 -> count),
        unsatisfied_count (score <= 2)
    """
    rated = [t for t in tickets if t.satisfaction_score is not None]
    distribution: dict[int, int] = {i: 0 for i in range(1, 6)}
    unsatisfied = 0

    for t in rated:
        score = t.satisfaction_score
        if score in distribution:
            distribution[score] += 1
        if score <= 2:
            unsatisfied += 1

    avg_score = (
        sum(t.satisfaction_score for t in rated) / len(rated)
        if rated
        else None
    )

    return {
        "rated_count": len(rated),
        "avg_score": avg_score,
        "score_distribution": distribution,
        "unsatisfied_count": unsatisfied,
    }


# ---------------------------------------------------------------------------
# Escalation metrics
# ---------------------------------------------------------------------------

def compute_escalation_metrics(tickets: List[SupportTicket]) -> dict:
    """Compute engineering escalation statistics.

    Returns a dict with keys:
        total_tickets, escalated_count, escalation_rate,
        by_platform (dict of platform.value -> escalation count),
        bugs_per_platform (dict of platform.value -> escalation count, alias)
    """
    if not tickets:
        return {
            "total_tickets": 0,
            "escalated_count": 0,
            "escalation_rate": 0.0,
            "by_platform": {p.value: 0 for p in Platform},
            "bugs_per_platform": {p.value: 0 for p in Platform},
        }

    escalated = [t for t in tickets if t.escalated_to_eng]
    escalation_rate = len(escalated) / len(tickets)

    by_platform: dict[str, int] = {p.value: 0 for p in Platform}
    for t in escalated:
        by_platform[t.platform.value] += 1

    return {
        "total_tickets": len(tickets),
        "escalated_count": len(escalated),
        "escalation_rate": escalation_rate,
        "by_platform": by_platform,
        "bugs_per_platform": dict(by_platform),  # same data, semantic alias
    }


# ---------------------------------------------------------------------------
# Top issue categories
# ---------------------------------------------------------------------------

def top_issue_categories(
    tickets: List[SupportTicket], n: int = 5
) -> List[tuple]:
    """Return the top n ticket categories by volume as (category_value, count)
    tuples sorted in descending order."""
    counter: Counter = Counter(t.category.value for t in tickets)
    return counter.most_common(n)


# ---------------------------------------------------------------------------
# Weekly support report
# ---------------------------------------------------------------------------

def generate_support_report(
    tickets: List[SupportTicket], articles: List[KnowledgeArticle]
) -> str:
    """Generate a weekly support summary report as a formatted string."""

    sla = compute_sla_metrics(tickets)
    csat = compute_customer_satisfaction(tickets)
    esc = compute_escalation_metrics(tickets)
    top_cats = top_issue_categories(tickets)
    self_service = compute_self_service_rate(tickets, articles)
    gaps = identify_knowledge_gaps(tickets, articles)

    lines: List[str] = [
        "=" * 60,
        "  BLINK TECHNICAL SUPPORT — WEEKLY SUMMARY REPORT",
        "=" * 60,
        "",
        "── TICKET VOLUME ──────────────────────────────────────",
        f"  Total tickets        : {sla['total_tickets']}",
        f"  Resolved             : {sla['resolved_count']}",
        f"  Open                 : {sla['total_tickets'] - sla['resolved_count']}",
        "",
        "── SLA COMPLIANCE ─────────────────────────────────────",
        f"  SLA breach rate      : {sla['breach_rate']:.1%}",
        f"  Breached tickets     : {sla['breached_count']}",
    ]

    for priority, count in sla["by_priority"].items():
        lines.append(f"    {priority:<20}: {count} breach(es)")

    avg_res = sla["avg_resolution_hours"]
    lines.append(
        f"  Avg resolution time  : {avg_res:.1f} hrs" if avg_res else
        "  Avg resolution time  : N/A"
    )

    lines += [
        "",
        "── CUSTOMER SATISFACTION ──────────────────────────────",
        f"  Rated tickets        : {csat['rated_count']}",
    ]

    avg_score = csat["avg_score"]
    lines.append(
        f"  Average CSAT score   : {avg_score:.2f} / 5.00" if avg_score else
        "  Average CSAT score   : N/A (no ratings)"
    )
    lines.append(f"  Unsatisfied (≤2)     : {csat['unsatisfied_count']}")

    dist = csat["score_distribution"]
    lines.append("  Score distribution   :")
    for score in range(5, 0, -1):
        bar = "#" * dist[score]
        lines.append(f"    {score} ★  {bar:<20} ({dist[score]})")

    lines += [
        "",
        "── ENGINEERING ESCALATIONS ────────────────────────────",
        f"  Escalation rate      : {esc['escalation_rate']:.1%}",
        f"  Escalated tickets    : {esc['escalated_count']}",
        "  By platform          :",
    ]
    for platform, count in esc["by_platform"].items():
        if count > 0:
            lines.append(f"    {platform:<22}: {count}")

    lines += [
        "",
        "── TOP ISSUE CATEGORIES ───────────────────────────────",
    ]
    for cat, count in top_cats:
        lines.append(f"  {cat:<30}: {count}")

    lines += [
        "",
        "── KNOWLEDGE BASE ─────────────────────────────────────",
        f"  Self-service coverage: {self_service:.1%}",
        f"  Knowledge gaps       : {len(gaps)}",
    ]
    for gap in gaps[:5]:
        lines.append(f"    • {gap}")
    if len(gaps) > 5:
        lines.append(f"    … and {len(gaps) - 5} more")

    lines += [
        "",
        "=" * 60,
    ]

    return "\n".join(lines)
