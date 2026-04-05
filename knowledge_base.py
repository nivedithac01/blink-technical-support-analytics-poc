"""
knowledge_base.py — Knowledge article management, gap analysis, and self-service
rate computation for the Blink Technical Support Analytics Toolkit.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import List

from models import KnowledgeArticle, Platform, SupportTicket, TicketCategory


# ---------------------------------------------------------------------------
# Sample data
# ---------------------------------------------------------------------------

def get_sample_articles() -> List[KnowledgeArticle]:
    """Return 8 knowledge-base articles covering common Blink support topics."""

    now = datetime.now()

    return [
        KnowledgeArticle(
            id="KB-001",
            title="Troubleshooting Workday SSO and employee sync failures in Blink",
            category=TicketCategory.INTEGRATION_ISSUE,
            platform=Platform.WORKDAY,
            views=1842,
            helpful_votes=210,
            total_votes=240,
            created_at=now - timedelta(days=180),
            last_updated=now - timedelta(days=15),
        ),
        KnowledgeArticle(
            id="KB-002",
            title="Resolving Microsoft 365 OAuth token errors and SSO redirect issues",
            category=TicketCategory.AUTHENTICATION,
            platform=Platform.MICROSOFT_365,
            views=2310,
            helpful_votes=320,
            total_votes=350,
            created_at=now - timedelta(days=240),
            last_updated=now - timedelta(days=10),
        ),
        KnowledgeArticle(
            id="KB-003",
            title="Blink API: handling 429 rate-limit errors and implementing backoff",
            category=TicketCategory.API_ERROR,
            platform=Platform.CUSTOM_API,
            views=980,
            helpful_votes=145,
            total_votes=160,
            created_at=now - timedelta(days=120),
            last_updated=now - timedelta(days=30),
        ),
        KnowledgeArticle(
            id="KB-004",
            title="iOS and Android mobile app crash diagnostics and log collection",
            category=TicketCategory.MOBILE_APP,
            platform=Platform.MICROSOFT_365,
            views=760,
            helpful_votes=88,
            total_votes=110,
            created_at=now - timedelta(days=95),
            last_updated=now - timedelta(days=95),  # stale — exactly 95 days
        ),
        KnowledgeArticle(
            id="KB-005",
            title="Push notification delivery failures on Android — FCM firewall guide",
            category=TicketCategory.NOTIFICATION,
            platform=Platform.CUSTOM_API,
            views=540,
            helpful_votes=70,
            total_votes=80,
            created_at=now - timedelta(days=60),
            last_updated=now - timedelta(days=45),
        ),
        KnowledgeArticle(
            id="KB-006",
            title="Optimising Blink performance on low-bandwidth and warehouse Wi-Fi networks",
            category=TicketCategory.PERFORMANCE,
            platform=Platform.CUSTOM_API,
            views=430,
            helpful_votes=55,
            total_votes=65,
            created_at=now - timedelta(days=150),
            last_updated=now - timedelta(days=100),  # stale
        ),
        KnowledgeArticle(
            id="KB-007",
            title="New hire onboarding checklist not appearing — provisioning attribute fix",
            category=TicketCategory.ONBOARDING,
            platform=Platform.WORKDAY,
            views=310,
            helpful_votes=42,
            total_votes=50,
            created_at=now - timedelta(days=75),
            last_updated=now - timedelta(days=20),
        ),
        KnowledgeArticle(
            id="KB-008",
            title="Jira Cloud webhook configuration for Blink task notifications",
            category=TicketCategory.INTEGRATION_ISSUE,
            platform=Platform.JIRA,
            views=270,
            helpful_votes=30,
            total_votes=38,
            created_at=now - timedelta(days=50),
            last_updated=now - timedelta(days=50),  # exactly 50 days — not stale
        ),
    ]


# ---------------------------------------------------------------------------
# Article retrieval
# ---------------------------------------------------------------------------

def find_relevant_articles(
    ticket: SupportTicket, articles: List[KnowledgeArticle]
) -> List[KnowledgeArticle]:
    """Return articles whose category or platform matches the ticket."""
    return [
        a for a in articles
        if a.category == ticket.category or a.platform == ticket.platform
    ]


def get_stale_articles(articles: List[KnowledgeArticle]) -> List[KnowledgeArticle]:
    """Return articles that have not been updated in more than 90 days."""
    return [a for a in articles if a.is_stale]


def get_top_articles(
    articles: List[KnowledgeArticle], n: int = 5
) -> List[KnowledgeArticle]:
    """Return the top n articles sorted by view count (descending)."""
    return sorted(articles, key=lambda a: a.views, reverse=True)[:n]


# ---------------------------------------------------------------------------
# Gap analysis
# ---------------------------------------------------------------------------

def identify_knowledge_gaps(
    tickets: List[SupportTicket], articles: List[KnowledgeArticle]
) -> List[str]:
    """Return a list of gap descriptions for category/platform combos that
    have tickets but no matching knowledge article."""

    gaps: List[str] = []

    # Build sets of covered (category, platform) pairs
    covered_categories = {a.category for a in articles}
    covered_platforms = {a.platform for a in articles}

    seen: set[tuple] = set()
    for ticket in tickets:
        key = (ticket.category, ticket.platform)
        if key in seen:
            continue
        seen.add(key)

        has_category_article = ticket.category in covered_categories
        has_platform_article = ticket.platform in covered_platforms

        if not has_category_article:
            gaps.append(
                f"No knowledge article found for category: {ticket.category.value}"
            )
        if not has_platform_article:
            gaps.append(
                f"No knowledge article found for platform: {ticket.platform.value}"
            )

    return gaps


# ---------------------------------------------------------------------------
# Self-service rate
# ---------------------------------------------------------------------------

def compute_self_service_rate(
    tickets: List[SupportTicket], articles: List[KnowledgeArticle]
) -> float:
    """Return the proportion of tickets (0.0–1.0) that had at least one
    matching knowledge article available at the time of submission."""
    if not tickets:
        return 0.0

    matched = sum(
        1 for t in tickets if find_relevant_articles(t, articles)
    )
    return matched / len(tickets)
