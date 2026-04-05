# Blink Technical Support Analytics Toolkit

A Python toolkit demonstrating the core workflows of a Senior Technical Support Analyst at Blink — where customer-centric SaaS support meets engineering collaboration and scalable knowledge management.

## What It Demonstrates

| JD Requirement | Module |
|---|---|
| Go-to technical expert: reproduce issues, find workarounds | `support_desk.py` — triage, workaround, escalation |
| Knowledge base and self-service content | `knowledge_base.py` — gap analysis, article management |
| Escalation to engineering, bug tracking | `support_desk.py` — `escalate_ticket()`, BugReport |
| API and integration troubleshooting | models: Platform enum, Workday/M365/Jira/Salesforce |
| SLA compliance and reporting | `analytics.py` — SLA metrics, customer satisfaction |

## Architecture

```
blink-technical-support-analytics-poc/
├── models.py           # SupportTicket, KnowledgeArticle, BugReport, enums
├── support_desk.py     # Triage, workarounds, escalation, lifecycle
├── knowledge_base.py   # Article management, gap analysis, self-service
├── analytics.py        # SLA metrics, CSAT, escalation rates, reporting
└── tests/
    ├── test_models.py          (20+ tests)
    ├── test_support_desk.py    (24+ tests)
    ├── test_knowledge_base.py  (20+ tests)
    └── test_analytics.py       (20+ tests)
```

## Quick Start

```bash
pip install pytest
pytest tests/ -v
```
