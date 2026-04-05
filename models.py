"""
models.py — Core data models for Blink Technical Support Analytics Toolkit.

Defines enums, dataclasses, and SLA targets used throughout the POC.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class Priority(Enum):
    P1_CRITICAL = "P1_CRITICAL"
    P2_HIGH = "P2_HIGH"
    P3_MEDIUM = "P3_MEDIUM"
    P4_LOW = "P4_LOW"


class TicketStatus(Enum):
    OPEN = "OPEN"
    INVESTIGATING = "INVESTIGATING"
    AWAITING_CUSTOMER = "AWAITING_CUSTOMER"
    ESCALATED_TO_ENGINEERING = "ESCALATED_TO_ENGINEERING"
    WORKAROUND_PROVIDED = "WORKAROUND_PROVIDED"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class TicketCategory(Enum):
    INTEGRATION_ISSUE = "INTEGRATION_ISSUE"
    API_ERROR = "API_ERROR"
    AUTHENTICATION = "AUTHENTICATION"
    MOBILE_APP = "MOBILE_APP"
    NOTIFICATION = "NOTIFICATION"
    PERFORMANCE = "PERFORMANCE"
    ONBOARDING = "ONBOARDING"
    FEATURE_REQUEST = "FEATURE_REQUEST"


class Platform(Enum):
    WORKDAY = "WORKDAY"
    MICROSOFT_365 = "MICROSOFT_365"
    JIRA = "JIRA"
    SALESFORCE = "SALESFORCE"
    GOOGLE_WORKSPACE = "GOOGLE_WORKSPACE"
    CUSTOM_API = "CUSTOM_API"


class Channel(Enum):
    EMAIL = "EMAIL"
    CHAT = "CHAT"
    PHONE = "PHONE"
    SLACK = "SLACK"


# ---------------------------------------------------------------------------
# SLA targets (hours per priority)
# ---------------------------------------------------------------------------

SLA_TARGETS: dict[Priority, int] = {
    Priority.P1_CRITICAL: 1,
    Priority.P2_HIGH: 4,
    Priority.P3_MEDIUM: 8,
    Priority.P4_LOW: 24,
}


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class SupportTicket:
    id: str
    title: str
    description: str
    priority: Priority
    status: TicketStatus
    category: TicketCategory
    platform: Platform
    channel: Channel
    reporter_email: str
    opened_at: datetime
    resolved_at: Optional[datetime] = None
    workaround_provided: bool = False
    escalated_to_eng: bool = False
    satisfaction_score: Optional[int] = None  # 1-5

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def is_open(self) -> bool:
        """True if the ticket has not yet been resolved or closed."""
        return self.status not in (TicketStatus.RESOLVED, TicketStatus.CLOSED)

    @property
    def resolution_hours(self) -> Optional[float]:
        """Hours from open to resolution; None if still open."""
        if self.resolved_at is None:
            return None
        delta = self.resolved_at - self.opened_at
        return delta.total_seconds() / 3600

    @property
    def sla_target_hours(self) -> int:
        """SLA target in hours for this ticket's priority."""
        return SLA_TARGETS[self.priority]

    @property
    def sla_breached(self) -> bool:
        """True if the ticket breached its SLA.

        - For resolved tickets: resolution time exceeded the target.
        - For open tickets: time elapsed since opening exceeds the target.
        """
        target = self.sla_target_hours
        if self.resolved_at is not None:
            hours_taken = self.resolution_hours
            return hours_taken is not None and hours_taken > target
        # Open ticket — check elapsed time
        elapsed = (datetime.now() - self.opened_at).total_seconds() / 3600
        return elapsed > target

    @property
    def needs_escalation(self) -> bool:
        """True if the ticket warrants escalation to engineering."""
        if self.priority == Priority.P1_CRITICAL:
            return True
        if self.category == TicketCategory.API_ERROR and self.priority in (
            Priority.P1_CRITICAL,
            Priority.P2_HIGH,
        ):
            return True
        if self.category == TicketCategory.INTEGRATION_ISSUE and self.platform in (
            Platform.WORKDAY,
            Platform.MICROSOFT_365,
        ):
            return True
        return False


@dataclass
class KnowledgeArticle:
    id: str
    title: str
    category: TicketCategory
    platform: Platform
    views: int
    helpful_votes: int
    total_votes: int
    created_at: datetime
    last_updated: datetime

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def helpfulness_ratio(self) -> float:
        """Fraction of voters who found this article helpful (0.0 if no votes)."""
        if self.total_votes == 0:
            return 0.0
        return self.helpful_votes / self.total_votes

    @property
    def is_stale(self) -> bool:
        """True if the article has not been updated in more than 90 days."""
        return (datetime.now() - self.last_updated).days > 90


@dataclass
class BugReport:
    id: str
    ticket_id: str
    title: str
    platform: Platform
    severity: str
    status: str  # "open" | "in_review" | "fixed" | "won't_fix"
    reported_at: datetime
    fixed_at: Optional[datetime] = None

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def days_open(self) -> int:
        """Number of days the bug has been open (0 if fixed on same day)."""
        end = self.fixed_at if self.fixed_at is not None else datetime.now()
        return max(0, (end - self.reported_at).days)
