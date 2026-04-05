"""
support_desk.py — Ticket triage, workaround discovery, escalation, and lifecycle
management for the Blink Technical Support Analytics Toolkit.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import List, Optional

from models import (
    BugReport,
    Channel,
    Platform,
    Priority,
    SupportTicket,
    TicketCategory,
    TicketStatus,
)


# ---------------------------------------------------------------------------
# Sample data
# ---------------------------------------------------------------------------

def get_sample_tickets() -> List[SupportTicket]:
    """Return 12 realistic support tickets across categories, platforms, and
    priorities — a mix of resolved and open tickets."""

    now = datetime.now()

    tickets = [
        # 1 — Workday integration failure (P1, escalated)
        SupportTicket(
            id="TKT-001",
            title="Workday employee sync completely broken — no new hires appearing in Blink",
            description=(
                "Since the Workday 2024.R2 update, employee provisioning via the "
                "Workday integration has stopped. New hires are not appearing in Blink "
                "and existing users' department fields are stale. Affects 3 enterprise "
                "clients (>2,000 users combined)."
            ),
            priority=Priority.P1_CRITICAL,
            status=TicketStatus.ESCALATED_TO_ENGINEERING,
            category=TicketCategory.INTEGRATION_ISSUE,
            platform=Platform.WORKDAY,
            channel=Channel.PHONE,
            reporter_email="it.admin@retailcorp.com",
            opened_at=now - timedelta(hours=2),
            escalated_to_eng=True,
        ),
        # 2 — M365 SSO broken (P1, resolved)
        SupportTicket(
            id="TKT-002",
            title="Microsoft 365 SSO failing — 401 Unauthorized on all mobile clients",
            description=(
                "Users are unable to authenticate via Microsoft 365 SSO. The Blink "
                "mobile app returns a 401 Unauthorized error after the Azure AD redirect. "
                "Desktop web login works. Token exchange endpoint appears to be rejecting "
                "mobile client_id."
            ),
            priority=Priority.P1_CRITICAL,
            status=TicketStatus.RESOLVED,
            category=TicketCategory.AUTHENTICATION,
            platform=Platform.MICROSOFT_365,
            channel=Channel.SLACK,
            reporter_email="support@hospitalgroup.org",
            opened_at=now - timedelta(hours=5),
            resolved_at=now - timedelta(hours=4),
            satisfaction_score=5,
            escalated_to_eng=True,
        ),
        # 3 — API rate-limit error (P2)
        SupportTicket(
            id="TKT-003",
            title="Blink API returning 429 Too Many Requests during peak shift handover",
            description=(
                "During the 06:00 shift change, the client's custom scheduling app "
                "hammers the Blink API and consistently receives 429 errors. The "
                "integration falls back to polling every 5 seconds, which worsens the "
                "problem. Need rate-limit guidance and workaround."
            ),
            priority=Priority.P2_HIGH,
            status=TicketStatus.WORKAROUND_PROVIDED,
            category=TicketCategory.API_ERROR,
            platform=Platform.CUSTOM_API,
            channel=Channel.EMAIL,
            reporter_email="devops@logisticsco.com",
            opened_at=now - timedelta(hours=6),
            resolved_at=now - timedelta(hours=3),
            workaround_provided=True,
            satisfaction_score=4,
        ),
        # 4 — Jira integration: webhook not firing (P2)
        SupportTicket(
            id="TKT-004",
            title="Jira-to-Blink webhook not triggering task notifications",
            description=(
                "After upgrading to Jira Cloud, the webhook configured for Blink task "
                "notifications stopped firing. Jira logs show 200 OK for webhook delivery "
                "but Blink receives nothing. Verified endpoint URL is correct."
            ),
            priority=Priority.P2_HIGH,
            status=TicketStatus.INVESTIGATING,
            category=TicketCategory.INTEGRATION_ISSUE,
            platform=Platform.JIRA,
            channel=Channel.CHAT,
            reporter_email="pm@techstartup.io",
            opened_at=now - timedelta(hours=3),
        ),
        # 5 — Mobile app crash on iOS 17 (P2, resolved)
        SupportTicket(
            id="TKT-005",
            title="Blink app crashes on launch — iOS 17.4 devices",
            description=(
                "Multiple frontline workers report the Blink iOS app immediately crashes "
                "after the splash screen on devices running iOS 17.4. Android unaffected. "
                "Crash occurs before the login screen renders."
            ),
            priority=Priority.P2_HIGH,
            status=TicketStatus.RESOLVED,
            category=TicketCategory.MOBILE_APP,
            platform=Platform.MICROSOFT_365,
            channel=Channel.PHONE,
            reporter_email="fleet.support@retailchain.com",
            opened_at=now - timedelta(hours=10),
            resolved_at=now - timedelta(hours=7),
            satisfaction_score=4,
            escalated_to_eng=True,
        ),
        # 6 — Push notifications not delivered (P2)
        SupportTicket(
            id="TKT-006",
            title="Push notifications not delivered to Android devices on VPN",
            description=(
                "Frontline workers using Android devices behind the corporate VPN profile "
                "are not receiving Blink push notifications. iOS users on the same VPN "
                "receive them fine. Firebase Cloud Messaging may be blocked."
            ),
            priority=Priority.P2_HIGH,
            status=TicketStatus.AWAITING_CUSTOMER,
            category=TicketCategory.NOTIFICATION,
            platform=Platform.CUSTOM_API,
            channel=Channel.SLACK,
            reporter_email="mobile.admin@manufacturing.com",
            opened_at=now - timedelta(hours=8),
        ),
        # 7 — Salesforce feed integration (P3)
        SupportTicket(
            id="TKT-007",
            title="Salesforce opportunity updates not reflected in Blink news feed",
            description=(
                "The Salesforce-to-Blink news feed integration is publishing updates with "
                "a 4–6 hour delay. Real-time deal alerts configured in Salesforce are "
                "arriving long after the deal closes."
            ),
            priority=Priority.P3_MEDIUM,
            status=TicketStatus.INVESTIGATING,
            category=TicketCategory.INTEGRATION_ISSUE,
            platform=Platform.SALESFORCE,
            channel=Channel.EMAIL,
            reporter_email="sales.ops@insurancefirm.com",
            opened_at=now - timedelta(hours=12),
        ),
        # 8 — Onboarding checklist not visible (P3, resolved)
        SupportTicket(
            id="TKT-008",
            title="New hire onboarding checklist not visible for users provisioned via Workday",
            description=(
                "Users who are automatically provisioned through the Workday integration "
                "do not see the onboarding checklist on first login. Manually provisioned "
                "users see it correctly. Likely a provisioning attribute mapping issue."
            ),
            priority=Priority.P3_MEDIUM,
            status=TicketStatus.RESOLVED,
            category=TicketCategory.ONBOARDING,
            platform=Platform.WORKDAY,
            channel=Channel.EMAIL,
            reporter_email="hr.tech@hospitalitygroup.com",
            opened_at=now - timedelta(hours=20),
            resolved_at=now - timedelta(hours=14),
            workaround_provided=True,
            satisfaction_score=3,
        ),
        # 9 — Google Workspace auth token expiry (P3)
        SupportTicket(
            id="TKT-009",
            title="Google Workspace OAuth tokens expiring after 1 hour — users re-prompted",
            description=(
                "Users authenticated via Google Workspace are being asked to re-authenticate "
                "every hour. The Blink app should silently refresh tokens using the refresh "
                "token, but this is failing. Affects all Google Workspace customers."
            ),
            priority=Priority.P3_MEDIUM,
            status=TicketStatus.OPEN,
            category=TicketCategory.AUTHENTICATION,
            platform=Platform.GOOGLE_WORKSPACE,
            channel=Channel.CHAT,
            reporter_email="it@mediaagency.co.uk",
            opened_at=now - timedelta(hours=4),
        ),
        # 10 — Performance degradation (P3, resolved)
        SupportTicket(
            id="TKT-010",
            title="Blink feed loading >8 seconds on low-bandwidth warehouse Wi-Fi",
            description=(
                "Warehouse workers on 2.4 GHz Wi-Fi report the Blink content feed takes "
                "8–15 seconds to load. The same content loads in <2 seconds on office "
                "network. Likely an image optimisation or CDN edge caching issue."
            ),
            priority=Priority.P3_MEDIUM,
            status=TicketStatus.RESOLVED,
            category=TicketCategory.PERFORMANCE,
            platform=Platform.CUSTOM_API,
            channel=Channel.EMAIL,
            reporter_email="ops.it@warehouseco.com",
            opened_at=now - timedelta(hours=30),
            resolved_at=now - timedelta(hours=22),
            satisfaction_score=4,
        ),
        # 11 — Feature request (P4)
        SupportTicket(
            id="TKT-011",
            title="Request: bulk-archive completed onboarding checklists via API",
            description=(
                "Client would like an API endpoint to bulk-archive completed onboarding "
                "checklists. Currently must be done one-by-one in the admin portal. "
                "Affects large organisations with seasonal hiring (>500 hires/month)."
            ),
            priority=Priority.P4_LOW,
            status=TicketStatus.OPEN,
            category=TicketCategory.FEATURE_REQUEST,
            platform=Platform.CUSTOM_API,
            channel=Channel.EMAIL,
            reporter_email="api.team@seasonalretail.com",
            opened_at=now - timedelta(hours=48),
        ),
        # 12 — API auth error (P2, open)
        SupportTicket(
            id="TKT-012",
            title="API bearer token rejected — 403 Forbidden on content publishing endpoint",
            description=(
                "Client's integration is receiving a 403 Forbidden when calling the "
                "content publishing endpoint with a valid bearer token. Token has the "
                "correct content:write scope. Issue started after a Blink platform update "
                "last Tuesday."
            ),
            priority=Priority.P2_HIGH,
            status=TicketStatus.OPEN,
            category=TicketCategory.API_ERROR,
            platform=Platform.CUSTOM_API,
            channel=Channel.SLACK,
            reporter_email="integrations@newsplatform.com",
            opened_at=now - timedelta(hours=7),
        ),
    ]

    return tickets


# ---------------------------------------------------------------------------
# Triage
# ---------------------------------------------------------------------------

_TRIAGE_TEMPLATES: dict[TicketCategory, str] = {
    TicketCategory.INTEGRATION_ISSUE: (
        "Integration issue detected. Verify connector credentials, webhook signatures, "
        "and upstream platform status. Check Blink integration logs for HTTP error codes."
    ),
    TicketCategory.API_ERROR: (
        "API error. Capture full request/response headers and body. Confirm auth scope, "
        "token validity, and rate-limit headers (X-RateLimit-*). Check API changelog for "
        "breaking changes."
    ),
    TicketCategory.AUTHENTICATION: (
        "Authentication failure. Verify IdP metadata, redirect URIs, and token exchange "
        "flow. Confirm client_id matches the platform's OAuth app configuration."
    ),
    TicketCategory.MOBILE_APP: (
        "Mobile app issue. Collect device OS version, app version, and crash logs. "
        "Attempt to reproduce on the same OS version in the support test environment."
    ),
    TicketCategory.NOTIFICATION: (
        "Notification delivery issue. Confirm push notification permissions, FCM/APNS "
        "token registration, and network/firewall rules for notification endpoints."
    ),
    TicketCategory.PERFORMANCE: (
        "Performance degradation. Measure network latency, CDN response times, and "
        "payload sizes. Check for asset caching headers and image optimisation settings."
    ),
    TicketCategory.ONBOARDING: (
        "Onboarding issue. Verify provisioning attribute mappings and checklist assignment "
        "rules. Confirm new user group membership triggers the correct onboarding flow."
    ),
    TicketCategory.FEATURE_REQUEST: (
        "Feature request logged. Review against public roadmap. Capture use-case details "
        "and affected user count for product prioritisation."
    ),
}

_PRIORITY_SUFFIX: dict[Priority, str] = {
    Priority.P1_CRITICAL: " URGENT: Escalate immediately. SLA target: 1 hour.",
    Priority.P2_HIGH: " HIGH priority: Assign senior analyst. SLA target: 4 hours.",
    Priority.P3_MEDIUM: " Standard triage. SLA target: 8 hours.",
    Priority.P4_LOW: " Low priority. Schedule for next available slot. SLA target: 24 hours.",
}


def triage_ticket(ticket: SupportTicket) -> str:
    """Return a triage assessment string for the ticket."""
    base = _TRIAGE_TEMPLATES.get(
        ticket.category,
        "Review ticket details and assign to appropriate specialist.",
    )
    suffix = _PRIORITY_SUFFIX.get(ticket.priority, "")
    return f"[{ticket.priority.value}] {base}{suffix}"


# ---------------------------------------------------------------------------
# Workaround discovery
# ---------------------------------------------------------------------------

_WORKAROUNDS: dict[tuple[TicketCategory, Priority | None], str] = {
    (TicketCategory.API_ERROR, Priority.P1_CRITICAL): (
        "Immediate workaround: switch to the v1 legacy endpoint while the v2 issue is "
        "investigated. Update the base URL in your integration config to "
        "https://api.blink.com/v1/. Monitor rate-limit headers and implement exponential "
        "backoff (initial delay 1 s, max 32 s)."
    ),
    (TicketCategory.API_ERROR, Priority.P2_HIGH): (
        "Workaround: implement exponential backoff with jitter (start 500 ms, max 30 s). "
        "Cache read-only responses for up to 60 seconds to reduce request volume. "
        "Contact support to request a temporary rate-limit increase."
    ),
    (TicketCategory.AUTHENTICATION, None): (
        "Workaround: clear the Blink app cache and force a re-login. If SSO is broken, "
        "enable local-credential fallback in the admin portal under Settings > Auth > "
        "Fallback Login. Provide affected users with a temporary password until SSO is "
        "restored."
    ),
    (TicketCategory.NOTIFICATION, None): (
        "Workaround: whitelist Blink FCM endpoints (fcm.googleapis.com:443 and "
        "android.apis.google.com:443) in the corporate VPN/firewall split-tunnel config. "
        "Users can also enable in-app notification polling as a fallback."
    ),
    (TicketCategory.PERFORMANCE, None): (
        "Workaround: enable Low-Bandwidth Mode in the Blink admin portal "
        "(Settings > Performance > Low Bandwidth). This reduces image quality and "
        "disables auto-play video, cutting payload size by ~70%."
    ),
    (TicketCategory.INTEGRATION_ISSUE, None): (
        "Workaround: use the Blink bulk-import CSV API to manually sync employee records "
        "while the integration is investigated. Export from the upstream platform and "
        "upload via the admin portal or POST to /api/v2/users/bulk-import."
    ),
    (TicketCategory.ONBOARDING, None): (
        "Workaround: manually assign the onboarding checklist template to affected users "
        "via Admin > Users > [user] > Checklists > Assign. This can be scripted using "
        "the Blink API (PATCH /api/v2/users/{id}/checklists) for bulk remediation."
    ),
}


def find_workaround(ticket: SupportTicket) -> Optional[str]:
    """Return a workaround string for known issue patterns, or None."""
    # Exact match on (category, priority)
    key = (ticket.category, ticket.priority)
    if key in _WORKAROUNDS:
        return _WORKAROUNDS[key]
    # Fall back to category-only match (priority=None sentinel)
    key_no_priority = (ticket.category, None)
    if key_no_priority in _WORKAROUNDS:
        return _WORKAROUNDS[key_no_priority]
    return None


# ---------------------------------------------------------------------------
# Escalation
# ---------------------------------------------------------------------------

def should_escalate_to_engineering(ticket: SupportTicket) -> bool:
    """Determine whether a ticket should be escalated to the engineering team.

    Rules:
    - P1 always escalates.
    - P2 escalates if there is no workaround and the SLA has been breached.
    - API_ERROR with P1 or P2 always escalates.
    - INTEGRATION_ISSUE on Workday or M365 always escalates.
    """
    if ticket.priority == Priority.P1_CRITICAL:
        return True
    if ticket.category == TicketCategory.API_ERROR and ticket.priority in (
        Priority.P1_CRITICAL,
        Priority.P2_HIGH,
    ):
        return True
    if ticket.category == TicketCategory.INTEGRATION_ISSUE and ticket.platform in (
        Platform.WORKDAY,
        Platform.MICROSOFT_365,
    ):
        return True
    if ticket.priority == Priority.P2_HIGH:
        workaround = find_workaround(ticket)
        if workaround is None and ticket.sla_breached:
            return True
    return False


def escalate_ticket(ticket: SupportTicket) -> BugReport:
    """Create a BugReport from a support ticket that requires engineering attention."""
    severity_map: dict[Priority, str] = {
        Priority.P1_CRITICAL: "critical",
        Priority.P2_HIGH: "high",
        Priority.P3_MEDIUM: "medium",
        Priority.P4_LOW: "low",
    }
    return BugReport(
        id=f"BUG-{ticket.id}",
        ticket_id=ticket.id,
        title=f"[ENG] {ticket.title}",
        platform=ticket.platform,
        severity=severity_map[ticket.priority],
        status="open",
        reported_at=datetime.now(),
    )


# ---------------------------------------------------------------------------
# Ticket lifecycle
# ---------------------------------------------------------------------------

def resolve_ticket(ticket: SupportTicket, resolution_hours: float) -> SupportTicket:
    """Return an updated copy of the ticket marked as resolved."""
    from dataclasses import replace

    resolved_at = ticket.opened_at + timedelta(hours=resolution_hours)
    return replace(
        ticket,
        status=TicketStatus.RESOLVED,
        resolved_at=resolved_at,
    )


# ---------------------------------------------------------------------------
# Filter helpers
# ---------------------------------------------------------------------------

def get_open_tickets(tickets: List[SupportTicket]) -> List[SupportTicket]:
    return [t for t in tickets if t.is_open]


def get_escalated_tickets(tickets: List[SupportTicket]) -> List[SupportTicket]:
    return [t for t in tickets if t.escalated_to_eng]


def get_tickets_by_platform(
    tickets: List[SupportTicket], platform: Platform
) -> List[SupportTicket]:
    return [t for t in tickets if t.platform == platform]


def get_sla_breached_tickets(tickets: List[SupportTicket]) -> List[SupportTicket]:
    return [t for t in tickets if t.sla_breached]
