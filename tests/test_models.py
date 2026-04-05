"""
test_models.py — Tests for models.py (SupportTicket, KnowledgeArticle, BugReport).
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import datetime, timedelta

import pytest

from models import (
    BugReport,
    KnowledgeArticle,
    Platform,
    Priority,
    SLA_TARGETS,
    SupportTicket,
    TicketCategory,
    TicketStatus,
    Channel,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_ticket(
    priority=Priority.P2_HIGH,
    status=TicketStatus.OPEN,
    category=TicketCategory.API_ERROR,
    platform=Platform.CUSTOM_API,
    opened_offset_hours=-2,
    resolved_offset_hours=None,
    workaround_provided=False,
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
        id="TKT-TEST",
        title="Test ticket",
        description="Test description",
        priority=priority,
        status=status,
        category=category,
        platform=platform,
        channel=Channel.EMAIL,
        reporter_email="test@example.com",
        opened_at=opened_at,
        resolved_at=resolved_at,
        workaround_provided=workaround_provided,
        escalated_to_eng=escalated_to_eng,
        satisfaction_score=satisfaction_score,
    )


def make_article(
    category=TicketCategory.API_ERROR,
    platform=Platform.CUSTOM_API,
    helpful_votes=80,
    total_votes=100,
    last_updated_days_ago=10,
    views=500,
):
    now = datetime.now()
    return KnowledgeArticle(
        id="KB-TEST",
        title="Test article",
        category=category,
        platform=platform,
        views=views,
        helpful_votes=helpful_votes,
        total_votes=total_votes,
        created_at=now - timedelta(days=60),
        last_updated=now - timedelta(days=last_updated_days_ago),
    )


def make_bug(reported_days_ago=5, fixed_days_ago=None):
    now = datetime.now()
    fixed_at = now - timedelta(days=fixed_days_ago) if fixed_days_ago is not None else None
    return BugReport(
        id="BUG-001",
        ticket_id="TKT-001",
        title="Test bug",
        platform=Platform.WORKDAY,
        severity="high",
        status="open",
        reported_at=now - timedelta(days=reported_days_ago),
        fixed_at=fixed_at,
    )


# ---------------------------------------------------------------------------
# SLA_TARGETS
# ---------------------------------------------------------------------------

class TestSLATargets:
    def test_p1_target_is_one_hour(self):
        assert SLA_TARGETS[Priority.P1_CRITICAL] == 1

    def test_p2_target_is_four_hours(self):
        assert SLA_TARGETS[Priority.P2_HIGH] == 4

    def test_p3_target_is_eight_hours(self):
        assert SLA_TARGETS[Priority.P3_MEDIUM] == 8

    def test_p4_target_is_24_hours(self):
        assert SLA_TARGETS[Priority.P4_LOW] == 24


# ---------------------------------------------------------------------------
# SupportTicket.is_open
# ---------------------------------------------------------------------------

class TestSupportTicketIsOpen:
    def test_open_status_is_open(self):
        t = make_ticket(status=TicketStatus.OPEN)
        assert t.is_open is True

    def test_investigating_is_open(self):
        t = make_ticket(status=TicketStatus.INVESTIGATING)
        assert t.is_open is True

    def test_resolved_is_not_open(self):
        t = make_ticket(status=TicketStatus.RESOLVED)
        assert t.is_open is False

    def test_closed_is_not_open(self):
        t = make_ticket(status=TicketStatus.CLOSED)
        assert t.is_open is False

    def test_escalated_to_engineering_is_open(self):
        t = make_ticket(status=TicketStatus.ESCALATED_TO_ENGINEERING)
        assert t.is_open is True


# ---------------------------------------------------------------------------
# SupportTicket.resolution_hours
# ---------------------------------------------------------------------------

class TestSupportTicketResolutionHours:
    def test_unresolved_returns_none(self):
        t = make_ticket(resolved_offset_hours=None)
        assert t.resolution_hours is None

    def test_resolved_returns_correct_hours(self):
        t = make_ticket(opened_offset_hours=-4, resolved_offset_hours=0)
        assert t.resolution_hours == pytest.approx(4.0, abs=0.01)

    def test_resolved_2_hours_is_2(self):
        t = make_ticket(opened_offset_hours=-2, resolved_offset_hours=0)
        assert t.resolution_hours == pytest.approx(2.0, abs=0.01)


# ---------------------------------------------------------------------------
# SupportTicket.sla_target_hours
# ---------------------------------------------------------------------------

class TestSupportTicketSlaTargetHours:
    def test_p1_target(self):
        t = make_ticket(priority=Priority.P1_CRITICAL)
        assert t.sla_target_hours == 1

    def test_p2_target(self):
        t = make_ticket(priority=Priority.P2_HIGH)
        assert t.sla_target_hours == 4

    def test_p3_target(self):
        t = make_ticket(priority=Priority.P3_MEDIUM)
        assert t.sla_target_hours == 8

    def test_p4_target(self):
        t = make_ticket(priority=Priority.P4_LOW)
        assert t.sla_target_hours == 24


# ---------------------------------------------------------------------------
# SupportTicket.sla_breached
# ---------------------------------------------------------------------------

class TestSupportTicketSlaBreached:
    def test_resolved_within_sla_not_breached(self):
        # P2: 4h target, resolved in 2h
        t = make_ticket(
            priority=Priority.P2_HIGH,
            opened_offset_hours=-2,
            resolved_offset_hours=0,
        )
        assert t.sla_breached is False

    def test_resolved_beyond_sla_is_breached(self):
        # P1: 1h target, resolved in 3h
        t = make_ticket(
            priority=Priority.P1_CRITICAL,
            opened_offset_hours=-3,
            resolved_offset_hours=0,
        )
        assert t.sla_breached is True

    def test_open_ticket_within_sla_not_breached(self):
        # P4: 24h target, opened 1h ago
        t = make_ticket(priority=Priority.P4_LOW, opened_offset_hours=-1)
        assert t.sla_breached is False

    def test_open_ticket_past_sla_is_breached(self):
        # P1: 1h target, opened 5h ago
        t = make_ticket(priority=Priority.P1_CRITICAL, opened_offset_hours=-5)
        assert t.sla_breached is True


# ---------------------------------------------------------------------------
# SupportTicket.needs_escalation
# ---------------------------------------------------------------------------

class TestSupportTicketNeedsEscalation:
    def test_p1_always_needs_escalation(self):
        t = make_ticket(priority=Priority.P1_CRITICAL, category=TicketCategory.FEATURE_REQUEST)
        assert t.needs_escalation is True

    def test_p4_feature_request_no_escalation(self):
        t = make_ticket(priority=Priority.P4_LOW, category=TicketCategory.FEATURE_REQUEST)
        assert t.needs_escalation is False

    def test_api_error_p2_needs_escalation(self):
        t = make_ticket(priority=Priority.P2_HIGH, category=TicketCategory.API_ERROR)
        assert t.needs_escalation is True

    def test_integration_workday_needs_escalation(self):
        t = make_ticket(
            priority=Priority.P3_MEDIUM,
            category=TicketCategory.INTEGRATION_ISSUE,
            platform=Platform.WORKDAY,
        )
        assert t.needs_escalation is True

    def test_integration_m365_needs_escalation(self):
        t = make_ticket(
            priority=Priority.P3_MEDIUM,
            category=TicketCategory.INTEGRATION_ISSUE,
            platform=Platform.MICROSOFT_365,
        )
        assert t.needs_escalation is True

    def test_integration_jira_p3_no_escalation(self):
        t = make_ticket(
            priority=Priority.P3_MEDIUM,
            category=TicketCategory.INTEGRATION_ISSUE,
            platform=Platform.JIRA,
        )
        assert t.needs_escalation is False


# ---------------------------------------------------------------------------
# KnowledgeArticle.helpfulness_ratio
# ---------------------------------------------------------------------------

class TestKnowledgeArticleHelpfulnessRatio:
    def test_80_of_100_is_0_8(self):
        a = make_article(helpful_votes=80, total_votes=100)
        assert a.helpfulness_ratio == pytest.approx(0.8)

    def test_zero_votes_returns_zero(self):
        a = make_article(helpful_votes=0, total_votes=0)
        assert a.helpfulness_ratio == 0.0

    def test_all_helpful_is_1(self):
        a = make_article(helpful_votes=50, total_votes=50)
        assert a.helpfulness_ratio == pytest.approx(1.0)

    def test_none_helpful_is_0(self):
        a = make_article(helpful_votes=0, total_votes=50)
        assert a.helpfulness_ratio == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# KnowledgeArticle.is_stale
# ---------------------------------------------------------------------------

class TestKnowledgeArticleIsStale:
    def test_recently_updated_not_stale(self):
        a = make_article(last_updated_days_ago=10)
        assert a.is_stale is False

    def test_exactly_90_days_not_stale(self):
        a = make_article(last_updated_days_ago=90)
        assert a.is_stale is False

    def test_91_days_is_stale(self):
        a = make_article(last_updated_days_ago=91)
        assert a.is_stale is True

    def test_very_old_is_stale(self):
        a = make_article(last_updated_days_ago=365)
        assert a.is_stale is True


# ---------------------------------------------------------------------------
# BugReport.days_open
# ---------------------------------------------------------------------------

class TestBugReportDaysOpen:
    def test_open_bug_5_days(self):
        b = make_bug(reported_days_ago=5, fixed_days_ago=None)
        assert b.days_open == 5

    def test_fixed_bug_reports_correct_days(self):
        b = make_bug(reported_days_ago=10, fixed_days_ago=3)
        assert b.days_open == 7

    def test_fixed_same_day_is_zero(self):
        b = make_bug(reported_days_ago=0, fixed_days_ago=0)
        assert b.days_open == 0

    def test_days_open_non_negative(self):
        b = make_bug(reported_days_ago=1)
        assert b.days_open >= 0
