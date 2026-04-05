"""
test_support_desk.py — Tests for support_desk.py.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import datetime, timedelta

import pytest

from models import (
    BugReport,
    Channel,
    Platform,
    Priority,
    SupportTicket,
    TicketCategory,
    TicketStatus,
)
from support_desk import (
    escalate_ticket,
    find_workaround,
    get_escalated_tickets,
    get_open_tickets,
    get_sla_breached_tickets,
    get_sample_tickets,
    get_tickets_by_platform,
    resolve_ticket,
    should_escalate_to_engineering,
    triage_ticket,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_ticket(
    priority=Priority.P2_HIGH,
    status=TicketStatus.OPEN,
    category=TicketCategory.PERFORMANCE,
    platform=Platform.CUSTOM_API,
    opened_offset_hours=-2,
    resolved_offset_hours=None,
    escalated_to_eng=False,
):
    now = datetime.now()
    opened_at = now + timedelta(hours=opened_offset_hours)
    resolved_at = (
        now + timedelta(hours=resolved_offset_hours)
        if resolved_offset_hours is not None
        else None
    )
    return SupportTicket(
        id="TKT-T",
        title="Test ticket",
        description="Test",
        priority=priority,
        status=status,
        category=category,
        platform=platform,
        channel=Channel.EMAIL,
        reporter_email="test@example.com",
        opened_at=opened_at,
        resolved_at=resolved_at,
        escalated_to_eng=escalated_to_eng,
    )


# ---------------------------------------------------------------------------
# get_sample_tickets
# ---------------------------------------------------------------------------

class TestGetSampleTickets:
    def test_returns_12_tickets(self):
        tickets = get_sample_tickets()
        assert len(tickets) == 12

    def test_all_are_support_tickets(self):
        tickets = get_sample_tickets()
        assert all(isinstance(t, SupportTicket) for t in tickets)

    def test_mix_of_open_and_resolved(self):
        tickets = get_sample_tickets()
        open_tickets = [t for t in tickets if t.is_open]
        resolved_tickets = [t for t in tickets if not t.is_open]
        assert len(open_tickets) > 0
        assert len(resolved_tickets) > 0

    def test_contains_workday_ticket(self):
        tickets = get_sample_tickets()
        assert any(t.platform == Platform.WORKDAY for t in tickets)

    def test_contains_m365_ticket(self):
        tickets = get_sample_tickets()
        assert any(t.platform == Platform.MICROSOFT_365 for t in tickets)

    def test_contains_api_error_category(self):
        tickets = get_sample_tickets()
        assert any(t.category == TicketCategory.API_ERROR for t in tickets)

    def test_has_p1_ticket(self):
        tickets = get_sample_tickets()
        assert any(t.priority == Priority.P1_CRITICAL for t in tickets)


# ---------------------------------------------------------------------------
# triage_ticket
# ---------------------------------------------------------------------------

class TestTriageTicket:
    def test_returns_non_empty_string(self):
        t = make_ticket()
        result = triage_ticket(t)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_p1_triage_mentions_urgent(self):
        t = make_ticket(priority=Priority.P1_CRITICAL)
        result = triage_ticket(t)
        assert "URGENT" in result or "P1_CRITICAL" in result

    def test_api_error_triage_mentions_api(self):
        t = make_ticket(category=TicketCategory.API_ERROR)
        result = triage_ticket(t)
        assert "API" in result or "api" in result.lower()

    def test_integration_triage_mentions_integration(self):
        t = make_ticket(category=TicketCategory.INTEGRATION_ISSUE)
        result = triage_ticket(t)
        assert "ntegration" in result

    def test_authentication_triage_mentions_auth(self):
        t = make_ticket(category=TicketCategory.AUTHENTICATION)
        result = triage_ticket(t)
        assert "uth" in result.lower() or "Auth" in result

    def test_feature_request_triage_is_string(self):
        t = make_ticket(category=TicketCategory.FEATURE_REQUEST)
        result = triage_ticket(t)
        assert isinstance(result, str) and len(result) > 0

    def test_p4_triage_mentions_low_priority(self):
        t = make_ticket(priority=Priority.P4_LOW)
        result = triage_ticket(t)
        assert "Low" in result or "P4" in result or "24" in result


# ---------------------------------------------------------------------------
# find_workaround
# ---------------------------------------------------------------------------

class TestFindWorkaround:
    def test_p1_api_error_returns_workaround(self):
        t = make_ticket(priority=Priority.P1_CRITICAL, category=TicketCategory.API_ERROR)
        result = find_workaround(t)
        assert result is not None
        assert len(result) > 0

    def test_p2_api_error_returns_workaround(self):
        t = make_ticket(priority=Priority.P2_HIGH, category=TicketCategory.API_ERROR)
        result = find_workaround(t)
        assert result is not None

    def test_notification_returns_workaround(self):
        t = make_ticket(category=TicketCategory.NOTIFICATION)
        result = find_workaround(t)
        assert result is not None

    def test_authentication_returns_workaround(self):
        t = make_ticket(category=TicketCategory.AUTHENTICATION)
        result = find_workaround(t)
        assert result is not None

    def test_performance_returns_workaround(self):
        t = make_ticket(category=TicketCategory.PERFORMANCE)
        result = find_workaround(t)
        assert result is not None

    def test_feature_request_returns_none(self):
        t = make_ticket(category=TicketCategory.FEATURE_REQUEST, priority=Priority.P4_LOW)
        result = find_workaround(t)
        assert result is None


# ---------------------------------------------------------------------------
# should_escalate_to_engineering
# ---------------------------------------------------------------------------

class TestShouldEscalateToEngineering:
    def test_p1_always_true(self):
        t = make_ticket(priority=Priority.P1_CRITICAL, category=TicketCategory.FEATURE_REQUEST)
        assert should_escalate_to_engineering(t) is True

    def test_p4_feature_request_false(self):
        t = make_ticket(priority=Priority.P4_LOW, category=TicketCategory.FEATURE_REQUEST)
        assert should_escalate_to_engineering(t) is False

    def test_api_error_p2_true(self):
        t = make_ticket(priority=Priority.P2_HIGH, category=TicketCategory.API_ERROR)
        assert should_escalate_to_engineering(t) is True

    def test_api_error_p3_false(self):
        t = make_ticket(priority=Priority.P3_MEDIUM, category=TicketCategory.API_ERROR)
        assert should_escalate_to_engineering(t) is False

    def test_integration_workday_true(self):
        t = make_ticket(
            priority=Priority.P3_MEDIUM,
            category=TicketCategory.INTEGRATION_ISSUE,
            platform=Platform.WORKDAY,
        )
        assert should_escalate_to_engineering(t) is True

    def test_integration_m365_true(self):
        t = make_ticket(
            priority=Priority.P3_MEDIUM,
            category=TicketCategory.INTEGRATION_ISSUE,
            platform=Platform.MICROSOFT_365,
        )
        assert should_escalate_to_engineering(t) is True

    def test_p3_performance_false(self):
        t = make_ticket(priority=Priority.P3_MEDIUM, category=TicketCategory.PERFORMANCE)
        assert should_escalate_to_engineering(t) is False


# ---------------------------------------------------------------------------
# escalate_ticket
# ---------------------------------------------------------------------------

class TestEscalateTicket:
    def test_returns_bug_report(self):
        t = make_ticket(priority=Priority.P1_CRITICAL, category=TicketCategory.API_ERROR)
        bug = escalate_ticket(t)
        assert isinstance(bug, BugReport)

    def test_bug_id_references_ticket(self):
        t = make_ticket()
        t.id = "TKT-999"
        bug = escalate_ticket(t)
        assert t.id in bug.id or t.id == bug.ticket_id

    def test_bug_ticket_id_matches(self):
        t = make_ticket()
        t.id = "TKT-555"
        bug = escalate_ticket(t)
        assert bug.ticket_id == "TKT-555"

    def test_bug_platform_matches(self):
        t = make_ticket(platform=Platform.WORKDAY)
        bug = escalate_ticket(t)
        assert bug.platform == Platform.WORKDAY

    def test_p1_severity_is_critical(self):
        t = make_ticket(priority=Priority.P1_CRITICAL)
        bug = escalate_ticket(t)
        assert bug.severity == "critical"

    def test_p2_severity_is_high(self):
        t = make_ticket(priority=Priority.P2_HIGH)
        bug = escalate_ticket(t)
        assert bug.severity == "high"

    def test_bug_status_is_open(self):
        t = make_ticket()
        bug = escalate_ticket(t)
        assert bug.status == "open"

    def test_bug_title_contains_ticket_title(self):
        t = make_ticket()
        t.title = "Unique ticket title XYZ"
        bug = escalate_ticket(t)
        assert "Unique ticket title XYZ" in bug.title


# ---------------------------------------------------------------------------
# resolve_ticket
# ---------------------------------------------------------------------------

class TestResolveTicket:
    def test_status_is_resolved(self):
        t = make_ticket()
        resolved = resolve_ticket(t, resolution_hours=3.0)
        assert resolved.status == TicketStatus.RESOLVED

    def test_resolved_at_is_set(self):
        t = make_ticket()
        resolved = resolve_ticket(t, resolution_hours=2.0)
        assert resolved.resolved_at is not None

    def test_resolution_hours_matches(self):
        t = make_ticket(opened_offset_hours=-5)
        resolved = resolve_ticket(t, resolution_hours=5.0)
        assert resolved.resolution_hours == pytest.approx(5.0, abs=0.01)

    def test_original_ticket_unchanged(self):
        t = make_ticket()
        original_status = t.status
        resolve_ticket(t, resolution_hours=1.0)
        assert t.status == original_status


# ---------------------------------------------------------------------------
# Filter functions
# ---------------------------------------------------------------------------

class TestFilterFunctions:
    def setup_method(self):
        self.tickets = get_sample_tickets()

    def test_get_open_tickets_returns_only_open(self):
        open_t = get_open_tickets(self.tickets)
        assert all(t.is_open for t in open_t)

    def test_get_open_tickets_non_empty(self):
        open_t = get_open_tickets(self.tickets)
        assert len(open_t) > 0

    def test_get_escalated_tickets_returns_escalated(self):
        esc = get_escalated_tickets(self.tickets)
        assert all(t.escalated_to_eng for t in esc)

    def test_get_tickets_by_platform_workday(self):
        workday = get_tickets_by_platform(self.tickets, Platform.WORKDAY)
        assert all(t.platform == Platform.WORKDAY for t in workday)
        assert len(workday) > 0

    def test_get_tickets_by_platform_m365(self):
        m365 = get_tickets_by_platform(self.tickets, Platform.MICROSOFT_365)
        assert all(t.platform == Platform.MICROSOFT_365 for t in m365)

    def test_get_sla_breached_tickets_returns_list(self):
        breached = get_sla_breached_tickets(self.tickets)
        assert isinstance(breached, list)

    def test_get_sla_breached_tickets_all_breached(self):
        breached = get_sla_breached_tickets(self.tickets)
        assert all(t.sla_breached for t in breached)
