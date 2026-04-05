"""
test_analytics.py — Tests for analytics.py.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import datetime, timedelta

import pytest

from models import (
    Channel,
    Platform,
    Priority,
    SupportTicket,
    TicketCategory,
    TicketStatus,
)
from analytics import (
    compute_customer_satisfaction,
    compute_escalation_metrics,
    compute_sla_metrics,
    generate_support_report,
    top_issue_categories,
)
from knowledge_base import get_sample_articles
from support_desk import get_sample_tickets


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_ticket(
    priority=Priority.P3_MEDIUM,
    status=TicketStatus.OPEN,
    category=TicketCategory.PERFORMANCE,
    platform=Platform.CUSTOM_API,
    opened_offset_hours=-2,
    resolved_offset_hours=None,
    escalated_to_eng=False,
    satisfaction_score=None,
):
    now = datetime.now()
    opened_at = now + timedelta(hours=opened_offset_hours)
    resolved_at = (
        now + timedelta(hours=resolved_offset_hours)
        if resolved_offset_hours is not None
        else None
    )
    return SupportTicket(
        id="TKT-A",
        title="Analytics test ticket",
        description="Test",
        priority=priority,
        status=status if resolved_at is None else TicketStatus.RESOLVED,
        category=category,
        platform=platform,
        channel=Channel.EMAIL,
        reporter_email="test@example.com",
        opened_at=opened_at,
        resolved_at=resolved_at,
        escalated_to_eng=escalated_to_eng,
        satisfaction_score=satisfaction_score,
    )


# ---------------------------------------------------------------------------
# compute_sla_metrics
# ---------------------------------------------------------------------------

class TestComputeSlaMetrics:
    def test_returns_dict(self):
        result = compute_sla_metrics(get_sample_tickets())
        assert isinstance(result, dict)

    def test_has_required_keys(self):
        result = compute_sla_metrics(get_sample_tickets())
        required = {"total_tickets", "breached_count", "breach_rate", "by_priority",
                    "avg_resolution_hours", "resolved_count"}
        assert required.issubset(result.keys())

    def test_breach_rate_between_0_and_1(self):
        result = compute_sla_metrics(get_sample_tickets())
        assert 0.0 <= result["breach_rate"] <= 1.0

    def test_empty_tickets_returns_zeros(self):
        result = compute_sla_metrics([])
        assert result["total_tickets"] == 0
        assert result["breach_rate"] == 0.0
        assert result["avg_resolution_hours"] is None

    def test_total_tickets_count(self):
        tickets = get_sample_tickets()
        result = compute_sla_metrics(tickets)
        assert result["total_tickets"] == len(tickets)

    def test_by_priority_has_all_priorities(self):
        result = compute_sla_metrics(get_sample_tickets())
        for p in Priority:
            assert p.value in result["by_priority"]

    def test_breached_count_matches_breach_rate(self):
        tickets = get_sample_tickets()
        result = compute_sla_metrics(tickets)
        expected_rate = result["breached_count"] / result["total_tickets"]
        assert result["breach_rate"] == pytest.approx(expected_rate, abs=1e-9)

    def test_avg_resolution_hours_positive(self):
        # Use tickets that have resolved_at set
        resolved = [t for t in get_sample_tickets() if t.resolution_hours is not None]
        if resolved:
            result = compute_sla_metrics(resolved)
            assert result["avg_resolution_hours"] > 0

    def test_all_within_sla_breach_rate_zero(self):
        # P4 tickets opened 1 hour ago — should not breach (24h target)
        tickets = [make_ticket(priority=Priority.P4_LOW, opened_offset_hours=-1)]
        result = compute_sla_metrics(tickets)
        assert result["breach_rate"] == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# compute_customer_satisfaction
# ---------------------------------------------------------------------------

class TestComputeCustomerSatisfaction:
    def test_returns_dict(self):
        result = compute_customer_satisfaction(get_sample_tickets())
        assert isinstance(result, dict)

    def test_has_required_keys(self):
        result = compute_customer_satisfaction(get_sample_tickets())
        required = {"rated_count", "avg_score", "score_distribution", "unsatisfied_count"}
        assert required.issubset(result.keys())

    def test_no_rated_tickets_avg_is_none(self):
        tickets = [make_ticket(satisfaction_score=None)]
        result = compute_customer_satisfaction(tickets)
        assert result["avg_score"] is None

    def test_no_rated_tickets_rated_count_zero(self):
        tickets = [make_ticket(satisfaction_score=None)]
        result = compute_customer_satisfaction(tickets)
        assert result["rated_count"] == 0

    def test_avg_score_in_range(self):
        tickets = [
            make_ticket(satisfaction_score=5),
            make_ticket(satisfaction_score=3),
            make_ticket(satisfaction_score=1),
        ]
        result = compute_customer_satisfaction(tickets)
        assert 1.0 <= result["avg_score"] <= 5.0

    def test_unsatisfied_count_correct(self):
        tickets = [
            make_ticket(satisfaction_score=1),
            make_ticket(satisfaction_score=2),
            make_ticket(satisfaction_score=5),
        ]
        result = compute_customer_satisfaction(tickets)
        assert result["unsatisfied_count"] == 2

    def test_score_distribution_keys(self):
        result = compute_customer_satisfaction(get_sample_tickets())
        for score in range(1, 6):
            assert score in result["score_distribution"]

    def test_score_distribution_sums_to_rated_count(self):
        tickets = [make_ticket(satisfaction_score=i) for i in range(1, 6)]
        result = compute_customer_satisfaction(tickets)
        dist_sum = sum(result["score_distribution"].values())
        assert dist_sum == result["rated_count"]

    def test_empty_tickets(self):
        result = compute_customer_satisfaction([])
        assert result["rated_count"] == 0
        assert result["avg_score"] is None


# ---------------------------------------------------------------------------
# compute_escalation_metrics
# ---------------------------------------------------------------------------

class TestComputeEscalationMetrics:
    def test_returns_dict(self):
        result = compute_escalation_metrics(get_sample_tickets())
        assert isinstance(result, dict)

    def test_has_required_keys(self):
        result = compute_escalation_metrics(get_sample_tickets())
        required = {"total_tickets", "escalated_count", "escalation_rate",
                    "by_platform", "bugs_per_platform"}
        assert required.issubset(result.keys())

    def test_escalation_rate_between_0_and_1(self):
        result = compute_escalation_metrics(get_sample_tickets())
        assert 0.0 <= result["escalation_rate"] <= 1.0

    def test_empty_tickets_returns_zeros(self):
        result = compute_escalation_metrics([])
        assert result["total_tickets"] == 0
        assert result["escalation_rate"] == 0.0

    def test_escalation_rate_computation(self):
        tickets = [
            make_ticket(escalated_to_eng=True),
            make_ticket(escalated_to_eng=True),
            make_ticket(escalated_to_eng=False),
            make_ticket(escalated_to_eng=False),
        ]
        result = compute_escalation_metrics(tickets)
        assert result["escalation_rate"] == pytest.approx(0.5)

    def test_by_platform_has_all_platforms(self):
        result = compute_escalation_metrics(get_sample_tickets())
        for p in Platform:
            assert p.value in result["by_platform"]

    def test_escalated_count_correct(self):
        tickets = [
            make_ticket(escalated_to_eng=True),
            make_ticket(escalated_to_eng=False),
        ]
        result = compute_escalation_metrics(tickets)
        assert result["escalated_count"] == 1


# ---------------------------------------------------------------------------
# top_issue_categories
# ---------------------------------------------------------------------------

class TestTopIssueCategories:
    def test_returns_list(self):
        result = top_issue_categories(get_sample_tickets())
        assert isinstance(result, list)

    def test_returns_tuples(self):
        result = top_issue_categories(get_sample_tickets())
        assert all(isinstance(item, tuple) for item in result)

    def test_sorted_descending(self):
        result = top_issue_categories(get_sample_tickets(), n=5)
        counts = [c for _, c in result]
        assert counts == sorted(counts, reverse=True)

    def test_n_limits_results(self):
        result = top_issue_categories(get_sample_tickets(), n=3)
        assert len(result) <= 3

    def test_empty_tickets_returns_empty(self):
        result = top_issue_categories([])
        assert result == []


# ---------------------------------------------------------------------------
# generate_support_report
# ---------------------------------------------------------------------------

class TestGenerateSupportReport:
    def test_returns_string(self):
        result = generate_support_report(get_sample_tickets(), get_sample_articles())
        assert isinstance(result, str)

    def test_non_empty_string(self):
        result = generate_support_report(get_sample_tickets(), get_sample_articles())
        assert len(result) > 0

    def test_contains_blink_header(self):
        result = generate_support_report(get_sample_tickets(), get_sample_articles())
        assert "BLINK" in result

    def test_contains_sla_section(self):
        result = generate_support_report(get_sample_tickets(), get_sample_articles())
        assert "SLA" in result

    def test_contains_csat_section(self):
        result = generate_support_report(get_sample_tickets(), get_sample_articles())
        assert "SATISFACTION" in result or "CSAT" in result or "satisfaction" in result.lower()

    def test_contains_escalation_section(self):
        result = generate_support_report(get_sample_tickets(), get_sample_articles())
        assert "ESCALATION" in result or "escalat" in result.lower()

    def test_contains_knowledge_base_section(self):
        result = generate_support_report(get_sample_tickets(), get_sample_articles())
        assert "KNOWLEDGE" in result or "knowledge" in result.lower()

    def test_empty_tickets_still_returns_string(self):
        result = generate_support_report([], get_sample_articles())
        assert isinstance(result, str) and len(result) > 0
