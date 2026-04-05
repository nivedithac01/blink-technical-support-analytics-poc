"""
test_knowledge_base.py — Tests for knowledge_base.py.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import datetime, timedelta

import pytest

from models import (
    Channel,
    KnowledgeArticle,
    Platform,
    Priority,
    SupportTicket,
    TicketCategory,
    TicketStatus,
)
from knowledge_base import (
    compute_self_service_rate,
    find_relevant_articles,
    get_sample_articles,
    get_stale_articles,
    get_top_articles,
    identify_knowledge_gaps,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_ticket(
    category=TicketCategory.API_ERROR,
    platform=Platform.CUSTOM_API,
    priority=Priority.P3_MEDIUM,
):
    return SupportTicket(
        id="TKT-T",
        title="Test",
        description="Test",
        priority=priority,
        status=TicketStatus.OPEN,
        category=category,
        platform=platform,
        channel=Channel.EMAIL,
        reporter_email="t@example.com",
        opened_at=datetime.now() - timedelta(hours=2),
    )


def make_article(
    category=TicketCategory.API_ERROR,
    platform=Platform.CUSTOM_API,
    views=100,
    helpful_votes=80,
    total_votes=100,
    last_updated_days_ago=10,
):
    now = datetime.now()
    return KnowledgeArticle(
        id="KB-T",
        title="Test article",
        category=category,
        platform=platform,
        views=views,
        helpful_votes=helpful_votes,
        total_votes=total_votes,
        created_at=now - timedelta(days=60),
        last_updated=now - timedelta(days=last_updated_days_ago),
    )


# ---------------------------------------------------------------------------
# get_sample_articles
# ---------------------------------------------------------------------------

class TestGetSampleArticles:
    def test_returns_8_articles(self):
        articles = get_sample_articles()
        assert len(articles) == 8

    def test_all_are_knowledge_articles(self):
        articles = get_sample_articles()
        assert all(isinstance(a, KnowledgeArticle) for a in articles)

    def test_covers_workday_platform(self):
        articles = get_sample_articles()
        assert any(a.platform == Platform.WORKDAY for a in articles)

    def test_covers_m365_platform(self):
        articles = get_sample_articles()
        assert any(a.platform == Platform.MICROSOFT_365 for a in articles)

    def test_covers_integration_category(self):
        articles = get_sample_articles()
        assert any(a.category == TicketCategory.INTEGRATION_ISSUE for a in articles)


# ---------------------------------------------------------------------------
# find_relevant_articles
# ---------------------------------------------------------------------------

class TestFindRelevantArticles:
    def test_matches_by_category(self):
        ticket = make_ticket(category=TicketCategory.API_ERROR, platform=Platform.WORKDAY)
        article = make_article(category=TicketCategory.API_ERROR, platform=Platform.JIRA)
        results = find_relevant_articles(ticket, [article])
        assert article in results

    def test_matches_by_platform(self):
        ticket = make_ticket(category=TicketCategory.PERFORMANCE, platform=Platform.CUSTOM_API)
        article = make_article(category=TicketCategory.ONBOARDING, platform=Platform.CUSTOM_API)
        results = find_relevant_articles(ticket, [article])
        assert article in results

    def test_no_match_returns_empty(self):
        ticket = make_ticket(category=TicketCategory.FEATURE_REQUEST, platform=Platform.SALESFORCE)
        article = make_article(category=TicketCategory.MOBILE_APP, platform=Platform.JIRA)
        results = find_relevant_articles(ticket, [article])
        assert results == []

    def test_multiple_articles_filtered_correctly(self):
        ticket = make_ticket(category=TicketCategory.API_ERROR, platform=Platform.WORKDAY)
        a1 = make_article(category=TicketCategory.API_ERROR, platform=Platform.JIRA)
        a2 = make_article(category=TicketCategory.ONBOARDING, platform=Platform.WORKDAY)
        a3 = make_article(category=TicketCategory.PERFORMANCE, platform=Platform.SALESFORCE)
        results = find_relevant_articles(ticket, [a1, a2, a3])
        assert a1 in results
        assert a2 in results
        assert a3 not in results

    def test_returns_list(self):
        ticket = make_ticket()
        results = find_relevant_articles(ticket, [])
        assert isinstance(results, list)


# ---------------------------------------------------------------------------
# get_stale_articles
# ---------------------------------------------------------------------------

class TestGetStaleArticles:
    def test_stale_article_included(self):
        article = make_article(last_updated_days_ago=100)
        stale = get_stale_articles([article])
        assert article in stale

    def test_fresh_article_excluded(self):
        article = make_article(last_updated_days_ago=30)
        stale = get_stale_articles([article])
        assert article not in stale

    def test_exactly_90_days_not_stale(self):
        article = make_article(last_updated_days_ago=90)
        stale = get_stale_articles([article])
        assert article not in stale

    def test_91_days_is_stale(self):
        article = make_article(last_updated_days_ago=91)
        stale = get_stale_articles([article])
        assert article in stale

    def test_empty_list_returns_empty(self):
        assert get_stale_articles([]) == []

    def test_sample_articles_has_stale(self):
        articles = get_sample_articles()
        stale = get_stale_articles(articles)
        assert len(stale) > 0


# ---------------------------------------------------------------------------
# get_top_articles
# ---------------------------------------------------------------------------

class TestGetTopArticles:
    def test_returns_n_articles(self):
        articles = [make_article(views=i * 10) for i in range(10)]
        top = get_top_articles(articles, n=5)
        assert len(top) == 5

    def test_sorted_by_views_descending(self):
        a1 = make_article(views=100)
        a2 = make_article(views=500)
        a3 = make_article(views=250)
        top = get_top_articles([a1, a2, a3], n=3)
        assert top[0].views >= top[1].views >= top[2].views

    def test_default_n_is_5(self):
        articles = [make_article(views=i) for i in range(10)]
        top = get_top_articles(articles)
        assert len(top) == 5

    def test_fewer_than_n_returns_all(self):
        articles = [make_article(views=i) for i in range(3)]
        top = get_top_articles(articles, n=10)
        assert len(top) == 3


# ---------------------------------------------------------------------------
# identify_knowledge_gaps
# ---------------------------------------------------------------------------

class TestIdentifyKnowledgeGaps:
    def test_returns_list(self):
        tickets = [make_ticket()]
        articles = get_sample_articles()
        gaps = identify_knowledge_gaps(tickets, articles)
        assert isinstance(gaps, list)

    def test_no_gaps_when_fully_covered(self):
        ticket = make_ticket(
            category=TicketCategory.API_ERROR,
            platform=Platform.CUSTOM_API,
        )
        article = make_article(
            category=TicketCategory.API_ERROR,
            platform=Platform.CUSTOM_API,
        )
        gaps = identify_knowledge_gaps([ticket], [article])
        assert gaps == []

    def test_gap_detected_for_missing_category(self):
        ticket = make_ticket(
            category=TicketCategory.FEATURE_REQUEST,
            platform=Platform.CUSTOM_API,
        )
        article = make_article(
            category=TicketCategory.API_ERROR,
            platform=Platform.CUSTOM_API,
        )
        gaps = identify_knowledge_gaps([ticket], [article])
        assert any("FEATURE_REQUEST" in g for g in gaps)

    def test_empty_tickets_returns_empty(self):
        articles = get_sample_articles()
        gaps = identify_knowledge_gaps([], articles)
        assert gaps == []


# ---------------------------------------------------------------------------
# compute_self_service_rate
# ---------------------------------------------------------------------------

class TestComputeSelfServiceRate:
    def test_returns_float(self):
        tickets = [make_ticket()]
        articles = get_sample_articles()
        rate = compute_self_service_rate(tickets, articles)
        assert isinstance(rate, float)

    def test_rate_between_0_and_1(self):
        tickets = [make_ticket()]
        articles = get_sample_articles()
        rate = compute_self_service_rate(tickets, articles)
        assert 0.0 <= rate <= 1.0

    def test_empty_tickets_returns_zero(self):
        rate = compute_self_service_rate([], get_sample_articles())
        assert rate == 0.0

    def test_all_matched_returns_1(self):
        ticket = make_ticket(
            category=TicketCategory.API_ERROR, platform=Platform.CUSTOM_API
        )
        article = make_article(
            category=TicketCategory.API_ERROR, platform=Platform.CUSTOM_API
        )
        rate = compute_self_service_rate([ticket], [article])
        assert rate == pytest.approx(1.0)

    def test_none_matched_returns_0(self):
        ticket = make_ticket(
            category=TicketCategory.FEATURE_REQUEST, platform=Platform.SALESFORCE
        )
        article = make_article(
            category=TicketCategory.MOBILE_APP, platform=Platform.JIRA
        )
        rate = compute_self_service_rate([ticket], [article])
        assert rate == pytest.approx(0.0)

    def test_half_matched_returns_0_5(self):
        t1 = make_ticket(category=TicketCategory.API_ERROR, platform=Platform.CUSTOM_API)
        t2 = make_ticket(category=TicketCategory.FEATURE_REQUEST, platform=Platform.SALESFORCE)
        article = make_article(category=TicketCategory.API_ERROR, platform=Platform.CUSTOM_API)
        rate = compute_self_service_rate([t1, t2], [article])
        assert rate == pytest.approx(0.5)
