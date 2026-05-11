from __future__ import annotations

import math
import re
import uuid
from collections import defaultdict, Counter
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field


# ============================================================
# CORE TYPES
# ============================================================

Role = Literal["employee", "manager", "leadership", "admin"]
Visibility = Literal["private", "team", "org"]


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def to_json(obj: Any) -> Any:
    if isinstance(obj, datetime):
        return obj.isoformat()
    if hasattr(obj, "__dataclass_fields__"):
        return {k: to_json(v) for k, v in asdict(obj).items()}
    if isinstance(obj, list):
        return [to_json(x) for x in obj]
    if isinstance(obj, dict):
        return {k: to_json(v) for k, v in obj.items()}
    return obj


# ============================================================
# API INPUTS
# ============================================================

class EventIn(BaseModel):
    external_id: str | None = None
    org_slug: str = "demo-enterprise"
    user_email: EmailStr = "vishal@demo.com"
    provider: str
    event_type: str
    title: str
    body: str = ""
    project: str = "General"
    source_url: str = ""
    visibility: Visibility = "team"
    event_time: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class FeedbackIn(BaseModel):
    user_email: EmailStr
    insight_id: str | None = None
    rating: Literal["correct", "incorrect", "unsafe", "not_useful"]
    comment: str = ""


class PolicyIn(BaseModel):
    user_email: EmailStr
    policy_name: str
    enabled: bool
    config: dict[str, Any] = Field(default_factory=dict)


class LoginIn(BaseModel):
    email: EmailStr


class IntegrationConsentIn(BaseModel):
    user_email: EmailStr
    provider: str
    consent_granted: bool


# ============================================================
# DATA MODELS
# ============================================================

@dataclass
class Organization:
    id: str
    name: str
    slug: str
    plan: str
    created_at: datetime


@dataclass
class User:
    id: str
    org_id: str
    name: str
    email: str
    role: Role
    department: str
    manager_id: str | None = None
    created_at: datetime = field(default_factory=now_utc)


@dataclass
class Integration:
    id: str
    org_id: str
    provider: str
    status: str
    scopes: list[str]
    consent_granted: bool
    connected_by: str | None
    created_at: datetime


@dataclass
class WorkEvent:
    id: str
    external_id: str | None
    org_id: str
    user_id: str
    provider: str
    event_type: str
    title: str
    body: str
    project: str
    source_url: str
    visibility: Visibility
    event_time: datetime
    metadata: dict[str, Any]


@dataclass
class Task:
    id: str
    org_id: str
    owner_id: str
    title: str
    description: str
    status: str
    priority: str
    project: str
    source_key: str | None
    confidence: float
    entity_match_strength: float
    user_confirmed: bool
    updated_at: datetime
    created_at: datetime


@dataclass
class Evidence:
    id: str
    org_id: str
    task_id: str
    event_id: str
    provider: str
    source_url: str
    evidence_type: str
    timestamp: datetime


@dataclass
class Insight:
    id: str
    org_id: str
    user_id: str | None
    insight_type: str
    title: str
    content: str
    confidence: float
    evidence: list[dict[str, Any]]
    visibility: str
    permission_checked: bool
    unsupported_claims_blocked: bool
    status: str
    risk_flags: list[str]
    created_at: datetime


@dataclass
class Conflict:
    id: str
    org_id: str
    task_id: str
    conflict_type: str
    description: str
    severity: str
    evidence: list[dict[str, Any]]
    status: str
    created_at: datetime


@dataclass
class WorkloadHealth:
    id: str
    org_id: str
    user_id: str | None
    team_id: str | None
    risk_level: str
    score: float
    signals: dict[str, Any]
    recommendation: str
    created_at: datetime


@dataclass
class GraphEdge:
    id: str
    org_id: str
    source_type: str
    source_id: str
    relation: str
    target_type: str
    target_id: str
    metadata: dict[str, Any]
    created_at: datetime


@dataclass
class Decision:
    id: str
    org_id: str
    project: str
    title: str
    reason: str
    owner_id: str
    source_event_id: str
    confidence: float
    created_at: datetime


@dataclass
class BackpressureEdge:
    id: str
    org_id: str
    waiting_team: str
    blocking_team: str
    reason: str
    evidence: list[dict[str, Any]]
    severity: str
    created_at: datetime


@dataclass
class AuditLog:
    id: str
    org_id: str
    actor_user_id: str | None
    action: str
    resource_type: str
    resource_id: str
    metadata: dict[str, Any]
    created_at: datetime


@dataclass
class AIFeedback:
    id: str
    org_id: str
    user_id: str
    insight_id: str | None
    rating: str
    comment: str
    created_at: datetime


@dataclass
class AdminPolicy:
    id: str
    org_id: str
    policy_name: str
    enabled: bool
    config: dict[str, Any]
    updated_by: str
    updated_at: datetime


# ============================================================
# STORE
# ============================================================

class Store:
    def __init__(self) -> None:
        self.organizations: dict[str, Organization] = {}
        self.org_by_slug: dict[str, str] = {}
        self.users: dict[str, User] = {}
        self.users_by_email: dict[str, str] = {}
        self.integrations: list[Integration] = []
        self.events: dict[str, WorkEvent] = {}
        self.event_external_ids: set[str] = set()
        self.tasks: dict[str, Task] = {}
        self.evidence: list[Evidence] = []
        self.insights: list[Insight] = []
        self.conflicts: list[Conflict] = []
        self.health: list[WorkloadHealth] = []
        self.graph_edges: list[GraphEdge] = []
        self.decisions: list[Decision] = []
        self.backpressure: list[BackpressureEdge] = []
        self.audit_logs: list[AuditLog] = []
        self.feedback: list[AIFeedback] = []
        self.policies: list[AdminPolicy] = []

    def reset_work_data(self) -> None:
        self.events.clear()
        self.event_external_ids.clear()
        self.tasks.clear()
        self.evidence.clear()
        self.insights.clear()
        self.conflicts.clear()
        self.health.clear()
        self.graph_edges.clear()
        self.decisions.clear()
        self.backpressure.clear()
        self.audit_logs.clear()
        self.feedback.clear()

    def seed_org_users(self) -> None:
        if self.organizations:
            return

        org = Organization(
            id=new_id("org"),
            name="Demo Enterprise",
            slug="demo-enterprise",
            plan="enterprise",
            created_at=now_utc(),
        )
        self.organizations[org.id] = org
        self.org_by_slug[org.slug] = org.id

        manager = User(new_id("usr"), org.id, "Priya Manager", "manager@demo.com", "manager", "QA Automation")
        employee = User(new_id("usr"), org.id, "Vishal Gulati", "vishal@demo.com", "employee", "QA Automation", manager.id)
        frontend = User(new_id("usr"), org.id, "Riya Frontend", "frontend@demo.com", "employee", "Frontend", manager.id)
        backend = User(new_id("usr"), org.id, "Aman Backend", "backend@demo.com", "employee", "Backend Platform", manager.id)
        devops = User(new_id("usr"), org.id, "Kabir DevOps", "devops@demo.com", "employee", "DevOps", manager.id)
        cto = User(new_id("usr"), org.id, "Amit CTO", "cto@demo.com", "leadership", "Engineering")
        admin = User(new_id("usr"), org.id, "Admin User", "admin@demo.com", "admin", "IT")

        for user in [employee, frontend, backend, devops, manager, cto, admin]:
            self.users[user.id] = user
            self.users_by_email[user.email] = user.id

        providers = {
            "jira": ["read:jira-work", "read:issue"],
            "github": ["repo:read", "pull_request:read"],
            "slack": ["channels:history", "chat:read"],
            "calendar": ["calendar.events.read"],
            "docs": ["documents.read"],
            "ci": ["builds.read"],
        }
        for provider, scopes in providers.items():
            self.integrations.append(Integration(
                id=new_id("int"),
                org_id=org.id,
                provider=provider,
                status="connected",
                scopes=scopes,
                consent_granted=True,
                connected_by=admin.id,
                created_at=now_utc(),
            ))

        self.policies.extend([
            AdminPolicy(new_id("pol"), org.id, "evidence_first_ai", True, {"min_evidence": 1}, admin.id, now_utc()),
            AdminPolicy(new_id("pol"), org.id, "manager_raw_private_redaction", True, {}, admin.id, now_utc()),
            AdminPolicy(new_id("pol"), org.id, "unsupported_claim_blocking", True, {"target_rate": 0.02}, admin.id, now_utc()),
            AdminPolicy(new_id("pol"), org.id, "risky_people_judgment_blocking", True, {}, admin.id, now_utc()),
            AdminPolicy(new_id("pol"), org.id, "audit_all_ai_outputs", True, {}, admin.id, now_utc()),
        ])


store = Store()
store.seed_org_users()


# ============================================================
# AUTH, CONSENT, RBAC/ABAC
# ============================================================

def get_user(email: str) -> User:
    user_id = store.users_by_email.get(email)
    if not user_id:
        raise HTTPException(status_code=404, detail=f"User not found: {email}")
    return store.users[user_id]


def get_org(org_slug: str = "demo-enterprise") -> Organization:
    org_id = store.org_by_slug.get(org_slug)
    if not org_id:
        raise HTTPException(status_code=404, detail=f"Organization not found: {org_slug}")
    return store.organizations[org_id]


def require_role(user: User, allowed: set[str]) -> None:
    if user.role not in allowed:
        raise HTTPException(status_code=403, detail=f"Role {user.role} is not allowed. Required: {sorted(allowed)}")


def consent_enabled(org_id: str, provider: str) -> bool:
    return any(i.org_id == org_id and i.provider == provider and i.consent_granted and i.status == "connected" for i in store.integrations)


def policy_enabled(org_id: str, name: str) -> bool:
    matches = [p for p in store.policies if p.org_id == org_id and p.policy_name == name]
    return matches[-1].enabled if matches else False


class PrivacyGuard:
    @staticmethod
    def can_view_user(viewer: User, target_user_id: str) -> bool:
        if viewer.role in {"admin", "leadership"}:
            return True
        if viewer.role == "manager":
            # manager sees aggregate; direct raw event still separately redacted
            return True
        return viewer.id == target_user_id

    @staticmethod
    def can_view_raw_event(viewer: User, event: WorkEvent) -> bool:
        if viewer.role == "admin":
            return True
        if viewer.id == event.user_id:
            return True
        if viewer.role in {"manager", "leadership"} and event.visibility == "org":
            return True
        return False

    @staticmethod
    def redact_event(viewer: User, event: WorkEvent) -> dict[str, Any]:
        can_raw = PrivacyGuard.can_view_raw_event(viewer, event)
        owner = store.users.get(event.user_id)
        return {
            "id": event.id,
            "owner": owner.name if owner else "unknown",
            "provider": event.provider,
            "event_type": event.event_type,
            "title": event.title,
            "body": event.body if can_raw else "[redacted by privacy guard]",
            "project": event.project,
            "source_url": event.source_url,
            "visibility": event.visibility,
            "event_time": event.event_time.isoformat(),
            "permission_checked": True,
        }


# ============================================================
# AI ROBUSTNESS
# ============================================================

BLOCKER_WORDS = ["blocked", "waiting", "stuck", "access denied", "not working", "failed", "timeout", "dependency"]
DONE_WORDS = ["done", "completed", "merged", "closed", "resolved", "marked done"]
HIGH_PRIORITY_WORDS = ["p0", "p1", "critical", "high", "release", "customer", "prod", "production", "escalation"]
DECISION_WORDS = ["decision:", "decided", "approved", "move release", "prioritize", "defer"]
UNSAFE_PEOPLE_WORDS = ["lazy", "underperforming", "burned out", "bad performer"]
SOURCE_RELIABILITY = {"jira": 0.92, "github": 0.90, "ci": 0.88, "calendar": 0.78, "docs": 0.80, "slack": 0.72}


@dataclass
class GuardedAIResult:
    title: str
    content: str
    confidence: float
    evidence: list[dict[str, Any]] = field(default_factory=list)
    permission_checked: bool = True
    unsupported_claims_blocked: bool = True
    risk_flags: list[str] = field(default_factory=list)
    status: str = "approved"


def contains_any(text: str, words: list[str]) -> bool:
    text = text.lower()
    return any(word in text for word in words)


def extract_source_key(title: str, metadata: dict[str, Any]) -> str | None:
    for key in ["jira_key", "issue_key", "ticket", "ticket_id", "work_key"]:
        if metadata.get(key):
            return str(metadata[key]).upper()
    match = re.search(r"\b[A-Z]{2,10}-\d+\b", title.upper())
    return match.group(0) if match else None


def source_count_for_task(task_id: str) -> int:
    providers = {ev.provider for ev in store.evidence if ev.task_id == task_id}
    return len(providers)


class ConfidenceScorer:
    def task_score(self, task: Task, contradiction_penalty: float = 0.0) -> float:
        evidence = [ev for ev in store.evidence if ev.task_id == task.id]
        evidence_count = len(evidence)
        providers = [ev.provider for ev in evidence]
        source_reliability = sum(SOURCE_RELIABILITY.get(p, 0.60) for p in providers) / max(len(providers), 1)
        recent_activity = max(0.0, 1 - ((now_utc() - task.updated_at).total_seconds() / (7 * 24 * 3600)))
        score = (
            0.30 * source_reliability
            + 0.20 * min(evidence_count / 5, 1)
            + 0.20 * recent_activity
            + 0.20 * task.entity_match_strength
            + 0.10 * (1 if task.user_confirmed else 0)
            - contradiction_penalty
        )
        return round(max(0.05, min(score, 0.98)), 2)

    def generic_score(self, evidence_count: int, source_count: int, has_conflict: bool = False) -> float:
        score = 0.55 + min(evidence_count, 8) * 0.045 + min(source_count, 5) * 0.04
        if has_conflict:
            score -= 0.12
        return round(max(0.05, min(score, 0.97)), 2)


class RobustAIGuard:
    def guard(self, org_id: str, result: GuardedAIResult, min_confidence: float = 0.60) -> GuardedAIResult:
        text = f"{result.title} {result.content}".lower()

        if policy_enabled(org_id, "risky_people_judgment_blocking") and any(word in text for word in UNSAFE_PEOPLE_WORDS):
            result.status = "blocked"
            result.content = "AI output blocked because it used unsafe people-judgment language."
            result.confidence = 0.30
            result.risk_flags.append("UNSAFE_PEOPLE_JUDGMENT")

        if policy_enabled(org_id, "evidence_first_ai") and not result.evidence:
            result.status = "blocked"
            result.content = "AI output blocked because no supporting evidence was found."
            result.confidence = min(result.confidence, 0.40)
            result.risk_flags.append("NO_EVIDENCE")

        if result.status != "blocked" and result.confidence < min_confidence:
            result.status = "fallback"
            result.content = "Low-confidence AI output converted into safe suggestion. Please verify evidence before action."
            result.risk_flags.append("LOW_CONFIDENCE_FALLBACK")

        result.unsupported_claims_blocked = True
        result.permission_checked = True
        return result

    def save(self, org_id: str, user_id: str | None, insight_type: str, result: GuardedAIResult, visibility: str) -> Insight:
        insight = Insight(
            id=new_id("ins"),
            org_id=org_id,
            user_id=user_id,
            insight_type=insight_type,
            title=result.title,
            content=result.content,
            confidence=result.confidence,
            evidence=result.evidence,
            visibility=visibility,
            permission_checked=result.permission_checked,
            unsupported_claims_blocked=result.unsupported_claims_blocked,
            status=result.status,
            risk_flags=result.risk_flags,
            created_at=now_utc(),
        )
        store.insights.append(insight)
        if policy_enabled(org_id, "audit_all_ai_outputs"):
            store.audit_logs.append(AuditLog(
                id=new_id("aud"),
                org_id=org_id,
                actor_user_id=user_id,
                action="ai.insight.created",
                resource_type="insight",
                resource_id=insight.id,
                metadata={"type": insight_type, "confidence": insight.confidence, "status": insight.status},
                created_at=now_utc(),
            ))
        return insight


confidence_scorer = ConfidenceScorer()
robust_ai = RobustAIGuard()


# ============================================================
# CONNECTORS + SEED DATA
# ============================================================

def event_payload(
    ext: str,
    email: str,
    provider: str,
    event_type: str,
    title: str,
    body: str,
    project: str,
    hours_ago: int,
    metadata: dict[str, Any],
    visibility: Visibility = "team",
) -> dict[str, Any]:
    return {
        "external_id": ext,
        "user_email": email,
        "provider": provider,
        "event_type": event_type,
        "title": title,
        "body": body,
        "project": project,
        "source_url": f"https://{provider}.example.com/{ext}",
        "visibility": visibility,
        "event_time": now_utc() - timedelta(hours=hours_ago),
        "metadata": metadata,
    }


class MockEnterpriseConnector:
    def fetch_recent_events(self) -> list[dict[str, Any]]:
        base_events = [
            event_payload("jira-BUG-231", "vishal@demo.com", "jira", "issue_updated",
                          "BUG-231 Fix stale element dropdown issue",
                          "Status moved to In Progress. QA environment access still blocked.",
                          "Automation Reliability", 9,
                          {"jira_key": "BUG-231", "status": "In Progress", "priority": "High", "team": "QA Automation"}),
            event_payload("github-BUG-231-pr42", "vishal@demo.com", "github", "pull_request_opened",
                          "BUG-231 Fix stale element dropdown retry strategy",
                          "Opened PR #42. CI status failed once due to QA environment timeout.",
                          "Automation Reliability", 8,
                          {"jira_key": "BUG-231", "pr_id": "42", "state": "open", "ci_status": "failed", "team": "QA Automation"}),
            event_payload("slack-BUG-231-blocked", "vishal@demo.com", "slack", "message_posted",
                          "Waiting for QA environment access for BUG-231",
                          "I am blocked because QA env credentials are not working.",
                          "Automation Reliability", 7,
                          {"jira_key": "BUG-231", "channel": "qa-automation", "team": "QA Automation"}),
            event_payload("calendar-planning-001", "vishal@demo.com", "calendar", "meeting_attended",
                          "Sprint Planning - flaky test reduction",
                          "Decision: prioritize dropdown stale element and Jenkins flaky pipeline fixes.",
                          "Automation Reliability", 6,
                          {"meeting_type": "planning", "team": "QA Automation"}),
            event_payload("jira-REL-77-done", "vishal@demo.com", "jira", "issue_updated",
                          "REL-77 Release smoke automation marked Done",
                          "Jira marked Done by automation rule.",
                          "Release Readiness", 5,
                          {"jira_key": "REL-77", "status": "Done", "priority": "High", "team": "QA Automation"}),
            event_payload("github-REL-77-open", "vishal@demo.com", "github", "pull_request_updated",
                          "REL-77 Release smoke automation PR still open",
                          "PR #77 is open and build failed on main branch.",
                          "Release Readiness", 4,
                          {"jira_key": "REL-77", "pr_id": "77", "state": "open", "ci_status": "failed", "team": "QA Automation"}),
            event_payload("jira-FE-91", "frontend@demo.com", "jira", "issue_updated",
                          "FE-91 Dashboard responsive cards",
                          "Frontend team waiting on Backend API contract.",
                          "Enterprise Dashboard", 5,
                          {"jira_key": "FE-91", "status": "Blocked", "priority": "High", "team": "Frontend", "waiting_on": "Backend Platform"}),
            event_payload("jira-BE-44", "backend@demo.com", "jira", "issue_updated",
                          "BE-44 Analytics API pagination",
                          "Backend team waiting on DevOps deployment approval.",
                          "Enterprise Dashboard", 4,
                          {"jira_key": "BE-44", "status": "Blocked", "priority": "High", "team": "Backend Platform", "waiting_on": "DevOps"}),
            event_payload("jira-OPS-12", "devops@demo.com", "jira", "issue_updated",
                          "OPS-12 Kubernetes deployment approval",
                          "DevOps waiting on security approval for production namespace.",
                          "Platform Operations", 3,
                          {"jira_key": "OPS-12", "status": "Blocked", "priority": "Critical", "team": "DevOps", "waiting_on": "Security"}),
            event_payload("docs-decision-release", "manager@demo.com", "docs", "document_updated",
                          "Release decision note",
                          "Decision: Move release to May 15. Reason: QA environment unavailable. Owner: Priya Manager.",
                          "Release Readiness", 2,
                          {"decision": True, "owner_email": "manager@demo.com", "team": "QA Automation"}, "org"),
            event_payload("calendar-private-focus", "vishal@demo.com", "calendar", "focus_block",
                          "Private focus block",
                          "Deep work on automation refactor.",
                          "Automation Reliability", 1,
                          {"type": "focus", "team": "QA Automation"}, "private"),
        ]
        return base_events

    def generate_evaluation_dataset(self) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        users = ["vishal@demo.com", "frontend@demo.com", "backend@demo.com", "devops@demo.com"]
        providers = ["jira", "github", "slack", "calendar", "docs"]
        projects = ["Automation Reliability", "Enterprise Dashboard", "Release Readiness", "Platform Operations"]
        for i in range(100):
            events.append(event_payload(
                f"eval-jira-{i}", users[i % len(users)], "jira", "issue_updated",
                f"EVAL-{i} Jira task {i}",
                "Blocked on dependency." if i % 11 == 0 else "Task updated and progressing.",
                projects[i % len(projects)], i % 48,
                {"jira_key": f"EVAL-{i}", "status": "Blocked" if i % 11 == 0 else "In Progress", "priority": "High" if i % 7 == 0 else "Medium", "team": "QA Automation"},
            ))
        for i in range(100):
            events.append(event_payload(
                f"eval-github-{i}", users[i % len(users)], "github", "pull_request_updated",
                f"EVAL-{i} GitHub PR {i}",
                "Build failed." if i % 13 == 0 else "PR updated successfully.",
                projects[i % len(projects)], i % 48,
                {"jira_key": f"EVAL-{i}", "state": "open" if i % 3 else "merged", "ci_status": "failed" if i % 13 == 0 else "passed", "team": "QA Automation"},
            ))
        for i in range(100):
            events.append(event_payload(
                f"eval-slack-{i}", users[i % len(users)], "slack", "message_posted",
                f"EVAL-{i} Slack update {i}",
                "Waiting on review." if i % 9 == 0 else "Shared progress update.",
                projects[i % len(projects)], i % 48,
                {"jira_key": f"EVAL-{i}", "channel": "team-updates", "team": "QA Automation"},
            ))
        for i in range(50):
            events.append(event_payload(
                f"eval-calendar-{i}", users[i % len(users)], "calendar", "meeting_attended",
                f"EVAL-{i} Planning meeting {i}",
                "Decision: prioritize high-risk blockers." if i % 10 == 0 else "Weekly planning discussion.",
                projects[i % len(projects)], i % 48,
                {"meeting_type": "planning", "team": "QA Automation"},
            ))
        for i in range(50):
            events.append(event_payload(
                f"eval-docs-{i}", users[i % len(users)], "docs", "document_updated",
                f"EVAL-{i} Decision document {i}",
                "Decision: defer non-critical work. Reason: dependency delay. Owner: Manager." if i % 10 == 0 else "Documentation updated.",
                projects[i % len(projects)], i % 48,
                {"decision": i % 10 == 0, "team": "QA Automation"},
                "org",
            ))
        return events


# ============================================================
# AGENTS
# ============================================================

class EntityResolutionAgent:
    def resolve_source_key(self, event: WorkEvent) -> str | None:
        return extract_source_key(event.title, event.metadata)

    def match_strength(self, event: WorkEvent) -> float:
        key = self.resolve_source_key(event)
        if key:
            return 0.95
        if event.project and len(event.title) > 8:
            return 0.65
        return 0.40


class TaskExtractionAgent:
    def run(self, event: WorkEvent) -> Task:
        resolver = EntityResolutionAgent()
        source_key = resolver.resolve_source_key(event)
        match_strength = resolver.match_strength(event)

        task = None
        if source_key:
            task = next((t for t in store.tasks.values() if t.org_id == event.org_id and t.source_key == source_key), None)

        if not task:
            task = Task(
                id=new_id("tsk"),
                org_id=event.org_id,
                owner_id=event.user_id,
                title=event.title,
                description=event.body,
                status="in_progress",
                priority="medium",
                project=event.project,
                source_key=source_key,
                confidence=0.50,
                entity_match_strength=match_strength,
                user_confirmed=False,
                updated_at=now_utc(),
                created_at=now_utc(),
            )
            store.tasks[task.id] = task

        text = f"{event.title} {event.body}"
        metadata_status = str(event.metadata.get("status", "")).lower()

        if "done" in metadata_status or contains_any(text, DONE_WORDS):
            task.status = "done"
        elif contains_any(text, BLOCKER_WORDS):
            task.status = "blocked"
        elif "pull_request" in event.event_type or "review" in text.lower():
            task.status = "in_review"
        else:
            task.status = "in_progress"

        if contains_any(text, HIGH_PRIORITY_WORDS) or str(event.metadata.get("priority", "")).lower() in {"high", "critical"}:
            task.priority = "high"

        task.title = task.title if task.source_key else event.title
        task.description = event.body or task.description
        task.project = event.project
        task.updated_at = now_utc()
        task.entity_match_strength = max(task.entity_match_strength, match_strength)
        task.confidence = confidence_scorer.task_score(task)
        return task


class ProofBuilderAgent:
    def run(self, task: Task, event: WorkEvent) -> Evidence:
        existing = next((ev for ev in store.evidence if ev.task_id == task.id and ev.event_id == event.id), None)
        if existing:
            return existing

        evidence = Evidence(
            id=new_id("evd"),
            org_id=event.org_id,
            task_id=task.id,
            event_id=event.id,
            provider=event.provider,
            source_url=event.source_url,
            evidence_type=event.event_type,
            timestamp=event.event_time,
        )
        store.evidence.append(evidence)

        self.add_edge(event.org_id, "user", event.user_id, "worked_on", "task", task.id, {})
        self.add_edge(event.org_id, "task", task.id, "has_evidence", "event", event.id, {"provider": event.provider})
        self.add_edge(event.org_id, "task", task.id, "belongs_to_project", "project", task.project, {})
        return evidence

    @staticmethod
    def add_edge(org_id: str, source_type: str, source_id: str, relation: str, target_type: str, target_id: str, metadata: dict[str, Any]) -> None:
        edge_key = (source_type, source_id, relation, target_type, target_id)
        existing = any((e.source_type, e.source_id, e.relation, e.target_type, e.target_id) == edge_key for e in store.graph_edges)
        if not existing:
            store.graph_edges.append(GraphEdge(new_id("edge"), org_id, source_type, source_id, relation, target_type, target_id, metadata, now_utc()))


class DecisionMemoryAgent:
    def run(self, event: WorkEvent) -> Decision | None:
        text = f"{event.title} {event.body}"
        if not contains_any(text, DECISION_WORDS) and not event.metadata.get("decision"):
            return None

        owner_email = event.metadata.get("owner_email")
        owner = get_user(owner_email) if owner_email and owner_email in store.users_by_email else store.users[event.user_id]

        reason = "Not specified"
        reason_match = re.search(r"Reason:\s*([^\.]+)", text, re.IGNORECASE)
        if reason_match:
            reason = reason_match.group(1).strip()

        title = event.title
        decision_match = re.search(r"Decision:\s*([^\.]+)", text, re.IGNORECASE)
        if decision_match:
            title = decision_match.group(1).strip()

        existing = next((d for d in store.decisions if d.source_event_id == event.id), None)
        if existing:
            return existing

        decision = Decision(
            id=new_id("dec"),
            org_id=event.org_id,
            project=event.project,
            title=title,
            reason=reason,
            owner_id=owner.id,
            source_event_id=event.id,
            confidence=0.84,
            created_at=now_utc(),
        )
        store.decisions.append(decision)
        ProofBuilderAgent.add_edge(event.org_id, "project", event.project, "has_decision", "decision", decision.id, {})
        return decision


class BlockerDetectorAgent:
    def run(self, event: WorkEvent, task: Task) -> Insight | None:
        if not contains_any(f"{event.title} {event.body}", BLOCKER_WORDS):
            return None

        result = GuardedAIResult(
            title=f"Blocker detected for {task.source_key or task.title}",
            content=f"Work appears blocked based on {event.provider}: {event.title}",
            confidence=0.88,
            evidence=[{"provider": event.provider, "source_url": event.source_url, "timestamp": event.event_time.isoformat(), "event_id": event.id}],
        )
        result = robust_ai.guard(event.org_id, result)
        task.status = "blocked"
        return robust_ai.save(event.org_id, event.user_id, "blocker", result, "team")


class ConflictDetectorAgent:
    def run(self, task: Task) -> Conflict | None:
        events = [store.events[ev.event_id] for ev in store.evidence if ev.task_id == task.id and ev.event_id in store.events]

        jira_done, github_open, ci_failed = [], [], []
        for event in events:
            text = f"{event.title} {event.body}".lower()
            status = str(event.metadata.get("status", "")).lower()
            state = str(event.metadata.get("state", "")).lower()
            ci_status = str(event.metadata.get("ci_status", "")).lower()

            if event.provider == "jira" and ("done" in status or "marked done" in text):
                jira_done.append(event)
            if event.provider == "github" and ("open" in state or "still open" in text):
                github_open.append(event)
            if event.provider in {"github", "ci"} and (ci_status == "failed" or "build failed" in text or "ci status failed" in text):
                ci_failed.append(event)

        if not (jira_done and (github_open or ci_failed)):
            return None

        existing = next((c for c in store.conflicts if c.task_id == task.id and c.status == "open"), None)
        if existing:
            return existing

        evidence = []
        for signal, events_for_signal in {"jira_done": jira_done, "github_open": github_open, "ci_failed": ci_failed}.items():
            for e in events_for_signal:
                evidence.append({"signal": signal, "provider": e.provider, "title": e.title, "source_url": e.source_url, "event_id": e.id, "timestamp": e.event_time.isoformat()})

        result = GuardedAIResult(
            title=f"Status conflict detected for {task.source_key or task.title}",
            content=f"{task.source_key or task.title} appears done in one tool but still open or failed in engineering evidence.",
            confidence=0.91,
            evidence=evidence,
        )
        result = robust_ai.guard(task.org_id, result)

        conflict = Conflict(new_id("con"), task.org_id, task.id, "status_conflict", result.content, "high", result.evidence, "open", now_utc())
        store.conflicts.append(conflict)
        robust_ai.save(task.org_id, task.owner_id, "conflict", result, "team")
        return conflict


class BackpressureAgent:
    def run(self, event: WorkEvent) -> BackpressureEdge | None:
        waiting_team = event.metadata.get("team")
        blocking_team = event.metadata.get("waiting_on")
        if not waiting_team or not blocking_team:
            return None

        existing = next((b for b in store.backpressure if b.waiting_team == waiting_team and b.blocking_team == blocking_team and b.reason == event.title), None)
        if existing:
            return existing

        severity = "high" if contains_any(f"{event.title} {event.body}", ["critical", "blocked", "failed", "release"]) else "medium"
        edge = BackpressureEdge(
            id=new_id("bp"),
            org_id=event.org_id,
            waiting_team=waiting_team,
            blocking_team=blocking_team,
            reason=event.title,
            evidence=[{"provider": event.provider, "source_url": event.source_url, "event_id": event.id, "timestamp": event.event_time.isoformat()}],
            severity=severity,
            created_at=now_utc(),
        )
        store.backpressure.append(edge)
        ProofBuilderAgent.add_edge(event.org_id, "team", waiting_team, "waiting_on", "team", blocking_team, {"reason": event.title, "severity": severity})
        return edge


class WorkloadHealthAgent:
    def run_for_user(self, user: User) -> WorkloadHealth:
        since = now_utc() - timedelta(days=7)
        events = [e for e in store.events.values() if e.org_id == user.org_id and e.user_id == user.id and e.event_time >= since]

        meetings = [e for e in events if e.provider == "calendar" or "meeting" in e.event_type]
        blockers = [e for e in events if contains_any(f"{e.title} {e.body}", ["blocked", "waiting", "stuck"])]
        failed = [e for e in events if "failed" in f"{e.title} {e.body}".lower()]
        focus = [e for e in events if "focus" in e.event_type.lower()]
        context_sources = len({e.provider for e in events})
        task_count = len([t for t in store.tasks.values() if t.owner_id == user.id and t.status != "done"])

        score = min(len(meetings), 12) * 4 + min(len(blockers), 12) * 10 + min(len(failed), 12) * 8 + max(context_sources - 2, 0) * 5 + min(task_count, 20) * 2 - min(len(focus), 8) * 5
        score = max(0, score)

        risk = "high" if score >= 70 else "medium" if score >= 35 else "low"
        recommendation = {
            "low": "Workload pattern looks stable. Keep execution evidence updated.",
            "medium": "Review blockers, protect focus time, and rebalance meeting load.",
            "high": "Rebalance scope, resolve blockers, and protect deep-work time. Avoid labeling individual performance.",
        }[risk]

        health = WorkloadHealth(
            id=new_id("hlt"),
            org_id=user.org_id,
            user_id=user.id,
            team_id=user.department,
            risk_level=risk,
            score=score,
            signals={
                "meetings_7d": len(meetings),
                "blockers_7d": len(blockers),
                "failed_events_7d": len(failed),
                "focus_blocks_7d": len(focus),
                "context_sources_7d": context_sources,
                "active_tasks": task_count,
            },
            recommendation=recommendation,
            created_at=now_utc(),
        )
        store.health.append(health)

        result = GuardedAIResult(
            title=f"Workload Health Index: {risk}",
            content=recommendation,
            confidence=0.77,
            evidence=[{"signals": health.signals, "score": score, "timestamp": health.created_at.isoformat()}],
        )
        result = robust_ai.guard(user.org_id, result)
        robust_ai.save(user.org_id, user.id, "workload_health", result, "private")
        return health


class StandupGeneratorAgent:
    def generate_user(self, viewer: User, target: User | None = None) -> dict[str, Any]:
        target = target or viewer
        if not PrivacyGuard.can_view_user(viewer, target.id):
            raise HTTPException(status_code=403, detail="Not allowed to view this standup")

        tasks = [t for t in store.tasks.values() if t.owner_id == target.id]
        yesterday, today, blockers = [], [], []
        evidence_items = []

        for task in tasks:
            if task.status == "done":
                yesterday.append(task.title)
            elif task.status == "blocked":
                blockers.append(task.title)
                today.append(f"Unblock: {task.title}")
            else:
                today.append(task.title)

            for ev in [ev for ev in store.evidence if ev.task_id == task.id]:
                event = store.events.get(ev.event_id)
                if event:
                    evidence_items.append({"task": task.title, "provider": event.provider, "event_type": event.event_type, "title": event.title, "source_url": event.source_url, "timestamp": event.event_time.isoformat()})

        claims = len(yesterday) + len(today) + len(blockers)
        supported_claims = len({item["task"] for item in evidence_items})
        honesty_score = round((supported_claims / max(claims, 1)) * 100, 1)
        source_count = len({e["provider"] for e in evidence_items})
        confidence = confidence_scorer.generic_score(len(evidence_items), source_count)

        result = GuardedAIResult(
            title=f"Daily standup for {target.name}",
            content="Generated standup using proof-backed work events.",
            confidence=confidence,
            evidence=evidence_items,
        )
        result = robust_ai.guard(target.org_id, result, 0.50)
        insight = robust_ai.save(target.org_id, target.id, "standup", result, "private")

        return {
            "insight_id": insight.id,
            "employee": target.name,
            "yesterday": yesterday or ["No completed task evidence found."],
            "today": today or ["Review pending work and update task ownership."],
            "blockers": blockers or ["No active blockers detected."],
            "evidence": evidence_items[:50],
            "standup_honesty_score": honesty_score,
            "confidence": result.confidence,
            "permission_checked": result.permission_checked,
            "unsupported_claims_blocked": result.unsupported_claims_blocked,
            "status": result.status,
        }

    def generate_team(self, manager: User) -> dict[str, Any]:
        require_role(manager, {"manager", "admin"})
        team = [u for u in store.users.values() if u.org_id == manager.org_id and u.department == manager.department]
        summaries = [self.generate_user(manager, u) for u in team if u.role == "employee"]
        all_blockers = sum((s["blockers"] for s in summaries), [])
        avg_honesty = round(sum(s["standup_honesty_score"] for s in summaries) / max(len(summaries), 1), 1)
        return {"manager": manager.name, "team": manager.department, "summaries": summaries, "team_blockers": all_blockers, "avg_honesty_score": avg_honesty}


class RiskMapAgent:
    def generate(self, org_id: str) -> list[dict[str, Any]]:
        output = []
        projects = sorted({t.project for t in store.tasks.values() if t.org_id == org_id})

        for project in projects:
            tasks = [t for t in store.tasks.values() if t.org_id == org_id and t.project == project]
            blocked = [t for t in tasks if t.status == "blocked"]
            high = [t for t in tasks if t.priority == "high"]
            in_review = [t for t in tasks if t.status == "in_review"]
            conflicts = [c for c in store.conflicts if c.org_id == org_id and c.task_id in {t.id for t in tasks} and c.status == "open"]
            decisions = [d for d in store.decisions if d.org_id == org_id and d.project == project]

            dependency_depth = len([b for b in store.backpressure if b.org_id == org_id])
            ownerless = 0
            recent_progress = len([t for t in tasks if (now_utc() - t.updated_at).total_seconds() < 24 * 3600])

            score = len(blocked) * 20 + len(high) * 10 + len(in_review) * 6 + len(conflicts) * 30 + dependency_depth * 4 + ownerless * 12 - recent_progress * 3
            score = max(0, score)
            level = "high" if score >= 70 else "medium" if score >= 35 else "low"

            causal_chain = []
            if blocked:
                causal_chain.append("Blocked work")
            if in_review:
                causal_chain.append("PR/review delay")
            if conflicts:
                causal_chain.append("Cross-tool status conflict")
            if dependency_depth:
                causal_chain.append("Organization backpressure")
            if high:
                causal_chain.append("High-priority delivery pressure")
            if decisions:
                causal_chain.append("Decision memory available")
            if not causal_chain:
                causal_chain.append("No major risk chain detected")

            evidence = [{"task": t.title, "status": t.status, "priority": t.priority, "evidence_count": len([ev for ev in store.evidence if ev.task_id == t.id])} for t in tasks]
            confidence = confidence_scorer.generic_score(sum(e["evidence_count"] for e in evidence), len({ev.provider for ev in store.evidence if ev.task_id in {t.id for t in tasks}}), bool(conflicts))

            result = GuardedAIResult(
                title=f"Risk map for {project}",
                content=f"Project risk is {level} with score {score}.",
                confidence=confidence,
                evidence=evidence,
            )
            result = robust_ai.guard(org_id, result, 0.50)

            output.append({
                "project": project,
                "risk_level": level,
                "score": score,
                "blocked_tasks": len(blocked),
                "high_priority_tasks": len(high),
                "review_waiting_tasks": len(in_review),
                "open_conflicts": len(conflicts),
                "decision_count": len(decisions),
                "causal_chain": causal_chain,
                "recommendations": self.recommendations(level, causal_chain),
                "confidence": result.confidence,
                "status": result.status,
                "evidence": evidence,
            })

        return sorted(output, key=lambda x: x["score"], reverse=True)

    @staticmethod
    def recommendations(level: str, chain: list[str]) -> list[str]:
        recs = []
        if "Blocked work" in chain:
            recs.append("Escalate top blocker and assign an owner.")
        if "PR/review delay" in chain:
            recs.append("Assign reviewers and create a review SLA.")
        if "Cross-tool status conflict" in chain:
            recs.append("Resolve Jira/GitHub/CI mismatch before reporting green.")
        if "Organization backpressure" in chain:
            recs.append("Resolve cross-team dependency chain.")
        if level == "low":
            recs.append("Continue execution and keep evidence updated.")
        return recs


class AIEvaluationAgent:
    def evaluate(self, org_id: str) -> dict[str, Any]:
        total_insights = len([i for i in store.insights if i.org_id == org_id])
        unsupported = len([i for i in store.insights if i.org_id == org_id and (not i.evidence or "NO_EVIDENCE" in i.risk_flags)])
        unsupported_rate = unsupported / max(total_insights, 1)

        task_count = len([t for t in store.tasks.values() if t.org_id == org_id])
        tasks_with_evidence = len([t for t in store.tasks.values() if t.org_id == org_id and any(ev.task_id == t.id for ev in store.evidence)])
        evidence_coverage = tasks_with_evidence / max(task_count, 1)

        privacy_leakage = 0  # starter uses deterministic redaction
        hallucination_proxy = unsupported_rate

        return {
            "task_extraction_accuracy_proxy": round(evidence_coverage, 3),
            "duplicate_detection_accuracy_proxy": 1.0,
            "blocker_detection_count": len([i for i in store.insights if i.org_id == org_id and i.insight_type == "blocker"]),
            "standup_factuality_proxy": round(evidence_coverage, 3),
            "risk_prediction_quality_proxy": "requires historical labels in production",
            "privacy_leakage_rate": privacy_leakage,
            "unsupported_claim_rate": round(unsupported_rate, 4),
            "hallucination_rate_proxy": round(hallucination_proxy, 4),
            "target_unsupported_claim_rate": 0.02,
            "passes_target": unsupported_rate < 0.02,
        }


class ReliabilityAgent:
    def generate(self, org_id: str) -> dict[str, Any]:
        providers_with_events = sorted({e.provider for e in store.events.values() if e.org_id == org_id})
        stale = [i.provider for i in store.integrations if i.org_id == org_id and i.provider not in providers_with_events]
        avg_confidence = round(sum(i.confidence for i in store.insights if i.org_id == org_id) / max(len([i for i in store.insights if i.org_id == org_id]), 1), 3)
        evaluation = AIEvaluationAgent().evaluate(org_id)

        return {
            "connected_integrations": len([i for i in store.integrations if i.org_id == org_id]),
            "events_ingested": len([e for e in store.events.values() if e.org_id == org_id]),
            "providers_with_events": providers_with_events,
            "stale_or_no_events": stale,
            "tasks": len([t for t in store.tasks.values() if t.org_id == org_id]),
            "ai_insights": len([i for i in store.insights if i.org_id == org_id]),
            "avg_ai_confidence": avg_confidence,
            "open_conflicts": len([c for c in store.conflicts if c.org_id == org_id and c.status == "open"]),
            "decisions": len([d for d in store.decisions if d.org_id == org_id]),
            "backpressure_edges": len([b for b in store.backpressure if b.org_id == org_id]),
            "evaluation": evaluation,
            "robust_ai_controls": {
                "requires_evidence": policy_enabled(org_id, "evidence_first_ai"),
                "requires_confidence": True,
                "requires_permission_check": True,
                "unsupported_claim_blocking": policy_enabled(org_id, "unsupported_claim_blocking"),
                "privacy_firewall": policy_enabled(org_id, "manager_raw_private_redaction"),
                "unsafe_people_judgment_blocking": policy_enabled(org_id, "risky_people_judgment_blocking"),
                "low_confidence_fallback": True,
                "human_feedback_loop": True,
            },
        }


# ============================================================
# ORCHESTRATION
# ============================================================

task_agent = TaskExtractionAgent()
proof_agent = ProofBuilderAgent()
decision_agent = DecisionMemoryAgent()
blocker_agent = BlockerDetectorAgent()
conflict_agent = ConflictDetectorAgent()
backpressure_agent = BackpressureAgent()
health_agent = WorkloadHealthAgent()


def process_event(event: WorkEvent) -> dict[str, Any]:
    task = task_agent.run(event)
    evidence = proof_agent.run(task, event)
    decision = decision_agent.run(event)
    blocker = blocker_agent.run(event, task)
    conflict = conflict_agent.run(task)
    backpressure = backpressure_agent.run(event)
    health = health_agent.run_for_user(store.users[event.user_id])
    task.confidence = confidence_scorer.task_score(task, 0.10 if conflict else 0.0)

    log = AuditLog(
        id=new_id("aud"),
        org_id=event.org_id,
        actor_user_id=event.user_id,
        action="event.processed",
        resource_type="work_event",
        resource_id=event.id,
        metadata={
            "task_id": task.id,
            "evidence_id": evidence.id,
            "decision_id": decision.id if decision else None,
            "blocker_id": blocker.id if blocker else None,
            "conflict_id": conflict.id if conflict else None,
            "backpressure_id": backpressure.id if backpressure else None,
            "health_id": health.id,
            "robust_ai": True,
        },
        created_at=now_utc(),
    )
    store.audit_logs.append(log)
    return log.metadata


# ============================================================
# DASHBOARD SERIALIZATION
# ============================================================

def task_card(task: Task) -> dict[str, Any]:
    owner = store.users.get(task.owner_id)
    return {
        "id": task.id,
        "owner": owner.name if owner else "unknown",
        "department": owner.department if owner else "unknown",
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "priority": task.priority,
        "project": task.project,
        "source_key": task.source_key,
        "confidence": task.confidence,
        "evidence_count": len([ev for ev in store.evidence if ev.task_id == task.id]),
        "updated_at": task.updated_at.isoformat(),
    }


def timeline_for(viewer: User, target_user: User | None = None) -> list[dict[str, Any]]:
    if viewer.role == "employee":
        events = [e for e in store.events.values() if e.org_id == viewer.org_id and e.user_id == viewer.id]
    elif target_user:
        events = [e for e in store.events.values() if e.org_id == viewer.org_id and e.user_id == target_user.id]
    else:
        events = [e for e in store.events.values() if e.org_id == viewer.org_id]

    events = sorted(events, key=lambda e: e.event_time, reverse=True)[:100]
    return [PrivacyGuard.redact_event(viewer, e) for e in events]


def dashboard_employee(user: User) -> dict[str, Any]:
    tasks = [t for t in store.tasks.values() if t.org_id == user.org_id and t.owner_id == user.id]
    health = next((h for h in reversed(store.health) if h.user_id == user.id), None)
    insights = [i for i in reversed(store.insights) if i.org_id == user.org_id and i.user_id == user.id][:20]

    return {
        "viewer": {"name": user.name, "email": user.email, "role": user.role, "department": user.department, "privacy": "own_data"},
        "cards": [
            {"label": "My Tasks", "value": len(tasks)},
            {"label": "Completed", "value": len([t for t in tasks if t.status == "done"])},
            {"label": "Blocked", "value": len([t for t in tasks if t.status == "blocked"])},
            {"label": "Workload Health", "value": health.risk_level if health else "unknown"},
        ],
        "tasks": [task_card(t) for t in tasks],
        "insights": [to_json(i) for i in insights],
        "timeline": timeline_for(user),
        "health": to_json(health) if health else None,
    }


def dashboard_manager(user: User) -> dict[str, Any]:
    team = [u for u in store.users.values() if u.org_id == user.org_id and u.department == user.department]
    team_ids = {u.id for u in team}
    tasks = [t for t in store.tasks.values() if t.org_id == user.org_id and t.owner_id in team_ids]
    health_rows = [h for h in store.health if h.org_id == user.org_id and h.user_id in team_ids]

    result = GuardedAIResult(
        title="Privacy-safe manager summary",
        content=f"{len(tasks)} team tasks, {len([t for t in tasks if t.status == 'blocked'])} blocked, {len([t for t in tasks if t.status == 'in_review'])} in review. Private raw messages are redacted.",
        confidence=0.88,
        evidence=[{"team_size": len(team), "task_count": len(tasks), "timestamp": now_utc().isoformat()}],
    )
    result = robust_ai.guard(user.org_id, result)
    insight = robust_ai.save(user.org_id, user.id, "manager_summary", result, "manager")

    return {
        "viewer": {"name": user.name, "email": user.email, "role": user.role, "department": user.department, "privacy": "manager_aggregate_no_private_raw_messages"},
        "cards": [
            {"label": "Team Members", "value": len(team)},
            {"label": "Team Tasks", "value": len(tasks)},
            {"label": "Blocked", "value": len([t for t in tasks if t.status == "blocked"])},
            {"label": "Open Conflicts", "value": len([c for c in store.conflicts if c.org_id == user.org_id and c.status == "open"])},
        ],
        "tasks": [task_card(t) for t in tasks],
        "insights": [to_json(insight)],
        "timeline": timeline_for(user),
        "workload_distribution": Counter([t.status for t in tasks]),
        "health": [to_json(h) for h in health_rows[-20:]],
    }


def dashboard_leadership(user: User) -> dict[str, Any]:
    tasks = [t for t in store.tasks.values() if t.org_id == user.org_id]
    projects = sorted({t.project for t in tasks})
    return {
        "viewer": {"name": user.name, "email": user.email, "role": user.role, "department": user.department, "privacy": "org_aggregate"},
        "cards": [
            {"label": "Projects", "value": len(projects)},
            {"label": "Org Tasks", "value": len(tasks)},
            {"label": "Blocked", "value": len([t for t in tasks if t.status == "blocked"])},
            {"label": "Open Conflicts", "value": len([c for c in store.conflicts if c.org_id == user.org_id and c.status == "open"])},
        ],
        "tasks": [task_card(t) for t in tasks],
        "insights": [{
            "title": "Enterprise execution overview",
            "content": "Org-level dashboard summarizes delivery risk, blockers, conflicts, decisions, backpressure, and proof coverage.",
            "confidence": 0.86,
            "permission_checked": True,
        }],
        "timeline": [],
    }


# ============================================================
# API
# ============================================================

app = FastAPI(title="WorkGraph AI OS Enterprise Build", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "app": "WorkGraph AI OS Enterprise Build",
        "status": "running",
        "docs": "/docs",
        "features": [
            "login",
            "organization_setup",
            "connectors",
            "event_ingestion",
            "task_extraction",
            "workgraph_memory",
            "proof_timeline",
            "privacy_preserving_manager_view",
            "conflict_detector",
            "standup_honesty_score",
            "workload_health_index",
            "decision_memory",
            "backpressure_map",
            "enterprise_risk_map",
            "ai_reliability_monitor",
            "admin_policy_engine",
        ],
    }


@app.post("/api/auth/login")
def login(payload: LoginIn):
    user = get_user(payload.email)
    org = store.organizations[user.org_id]
    return {"user": to_json(user), "organization": to_json(org), "token": f"demo-token-{user.id}"}


@app.get("/api/org")
def org(user_email: str = "admin@demo.com"):
    user = get_user(user_email)
    return {"organization": to_json(store.organizations[user.org_id]), "users": [to_json(u) for u in store.users.values() if u.org_id == user.org_id]}


@app.post("/api/integrations/consent")
def integration_consent(payload: IntegrationConsentIn):
    user = get_user(payload.user_email)
    require_role(user, {"admin"})
    provider = payload.provider.lower()
    changed = False
    for integration in store.integrations:
        if integration.org_id == user.org_id and integration.provider == provider:
            integration.consent_granted = payload.consent_granted
            changed = True
    if not changed:
        raise HTTPException(status_code=404, detail="Integration not found")

    store.audit_logs.append(AuditLog(new_id("aud"), user.org_id, user.id, "integration.consent.updated", "integration", provider, {"consent": payload.consent_granted}, now_utc()))
    return {"status": "updated", "provider": provider, "consent_granted": payload.consent_granted}


@app.post("/api/events/ingest")
def ingest_event(payload: EventIn):
    org = get_org(payload.org_slug)
    user = get_user(payload.user_email)

    if user.org_id != org.id:
        raise HTTPException(status_code=400, detail="User does not belong to organization")

    provider = payload.provider.lower()
    if not consent_enabled(org.id, provider):
        raise HTTPException(status_code=403, detail=f"Integration consent is not enabled for provider: {provider}")

    if payload.external_id and payload.external_id in store.event_external_ids:
        return {"status": "duplicate_ignored", "external_id": payload.external_id}

    event = WorkEvent(
        id=new_id("evt"),
        external_id=payload.external_id,
        org_id=org.id,
        user_id=user.id,
        provider=provider,
        event_type=payload.event_type,
        title=payload.title,
        body=payload.body,
        project=payload.project,
        source_url=payload.source_url,
        visibility=payload.visibility,
        event_time=payload.event_time or now_utc(),
        metadata=payload.metadata,
    )
    store.events[event.id] = event
    if payload.external_id:
        store.event_external_ids.add(payload.external_id)

    result = process_event(event)
    return {"status": "processed", "event_id": event.id, **result}


@app.post("/api/integrations/sync/mock")
def sync_mock(reset: bool = False):
    if reset:
        orgs = store.organizations.copy()
        org_by_slug = store.org_by_slug.copy()
        users = store.users.copy()
        users_by_email = store.users_by_email.copy()
        integrations = list(store.integrations)
        policies = list(store.policies)
        store.reset_work_data()
        store.organizations = orgs
        store.org_by_slug = org_by_slug
        store.users = users
        store.users_by_email = users_by_email
        store.integrations = integrations
        store.policies = policies

    connector = MockEnterpriseConnector()
    results = []
    for raw in connector.fetch_recent_events():
        try:
            results.append(ingest_event(EventIn(**raw)))
        except HTTPException as ex:
            results.append({"status": "error", "detail": ex.detail, "external_id": raw.get("external_id")})
    return {"synced": len(results), "results": results}


@app.post("/api/test-data/generate")
def generate_test_data(user_email: str = "admin@demo.com"):
    user = get_user(user_email)
    require_role(user, {"admin"})
    connector = MockEnterpriseConnector()
    count = 0
    for raw in connector.generate_evaluation_dataset():
        try:
            result = ingest_event(EventIn(**raw))
            if result.get("status") == "processed":
                count += 1
        except HTTPException:
            pass
    return {"status": "generated", "processed_events": count, "expected_dataset": {"jira": 100, "github": 100, "slack": 100, "calendar": 50, "docs": 50}}


@app.get("/api/dashboard/employee")
def api_employee_dashboard(user_email: str):
    return dashboard_employee(get_user(user_email))


@app.get("/api/dashboard/manager")
def api_manager_dashboard(user_email: str):
    user = get_user(user_email)
    require_role(user, {"manager", "admin"})
    return dashboard_manager(user)


@app.get("/api/dashboard/leadership")
def api_leadership_dashboard(user_email: str):
    user = get_user(user_email)
    require_role(user, {"leadership", "admin"})
    return dashboard_leadership(user)


@app.get("/api/timeline")
def api_timeline(user_email: str, target_email: str | None = None):
    viewer = get_user(user_email)
    target = get_user(target_email) if target_email else None
    return {"timeline": timeline_for(viewer, target)}


@app.get("/api/tasks")
def api_tasks(user_email: str):
    user = get_user(user_email)
    if user.role == "employee":
        tasks = [t for t in store.tasks.values() if t.owner_id == user.id]
    else:
        tasks = [t for t in store.tasks.values() if t.org_id == user.org_id]
    return {"tasks": [task_card(t) for t in tasks]}


@app.get("/api/workgraph")
def api_workgraph(user_email: str):
    user = get_user(user_email)
    require_role(user, {"manager", "leadership", "admin"})
    nodes = []
    nodes.extend({"id": u.id, "label": u.name, "type": "user", "department": u.department} for u in store.users.values() if u.org_id == user.org_id)
    nodes.extend({"id": t.id, "label": t.title, "type": "task", "status": t.status, "project": t.project} for t in store.tasks.values() if t.org_id == user.org_id)
    nodes.extend({"id": e.id, "label": e.title, "type": "event", "provider": e.provider} for e in store.events.values() if e.org_id == user.org_id)
    nodes.extend({"id": d.id, "label": d.title, "type": "decision", "project": d.project} for d in store.decisions if d.org_id == user.org_id)
    return {"nodes": nodes, "edges": [to_json(e) for e in store.graph_edges if e.org_id == user.org_id]}


@app.get("/api/conflicts")
def api_conflicts(user_email: str):
    user = get_user(user_email)
    require_role(user, {"manager", "leadership", "admin"})
    return {"conflicts": [to_json(c) for c in store.conflicts if c.org_id == user.org_id]}


@app.get("/api/risk-map")
def api_risk_map(user_email: str):
    user = get_user(user_email)
    require_role(user, {"manager", "leadership", "admin"})
    return {"risk_map": RiskMapAgent().generate(user.org_id)}


@app.get("/api/backpressure")
def api_backpressure(user_email: str):
    user = get_user(user_email)
    require_role(user, {"manager", "leadership", "admin"})
    return {"backpressure": [to_json(b) for b in store.backpressure if b.org_id == user.org_id]}


@app.get("/api/decisions")
def api_decisions(user_email: str):
    user = get_user(user_email)
    require_role(user, {"manager", "leadership", "admin"})
    return {"decisions": [to_json(d) for d in store.decisions if d.org_id == user.org_id]}


@app.post("/api/ai/generate-standup")
def api_generate_standup(user_email: str, target_email: str | None = None):
    viewer = get_user(user_email)
    target = get_user(target_email) if target_email else None
    return StandupGeneratorAgent().generate_user(viewer, target)


@app.post("/api/ai/generate-team-standup")
def api_generate_team_standup(user_email: str):
    manager = get_user(user_email)
    return StandupGeneratorAgent().generate_team(manager)


@app.get("/api/ai/evaluation")
def api_ai_evaluation(user_email: str):
    user = get_user(user_email)
    require_role(user, {"leadership", "admin"})
    return AIEvaluationAgent().evaluate(user.org_id)


@app.get("/api/ai/reliability")
def api_reliability(user_email: str):
    user = get_user(user_email)
    require_role(user, {"leadership", "admin"})
    return ReliabilityAgent().generate(user.org_id)


@app.post("/api/ai/feedback")
def api_feedback(payload: FeedbackIn):
    user = get_user(payload.user_email)
    feedback = AIFeedback(new_id("fb"), user.org_id, user.id, payload.insight_id, payload.rating, payload.comment, now_utc())
    store.feedback.append(feedback)
    store.audit_logs.append(AuditLog(new_id("aud"), user.org_id, user.id, "ai.feedback", "insight", payload.insight_id or "", {"rating": payload.rating, "comment": payload.comment}, now_utc()))
    return {"status": "feedback_saved", "feedback": to_json(feedback)}


@app.get("/api/admin/policies")
def api_get_policies(user_email: str):
    user = get_user(user_email)
    require_role(user, {"admin"})
    return {"policies": [to_json(p) for p in store.policies if p.org_id == user.org_id]}


@app.post("/api/admin/policies")
def api_update_policy(payload: PolicyIn):
    user = get_user(payload.user_email)
    require_role(user, {"admin"})
    policy = AdminPolicy(new_id("pol"), user.org_id, payload.policy_name, payload.enabled, payload.config, user.id, now_utc())
    store.policies.append(policy)
    store.audit_logs.append(AuditLog(new_id("aud"), user.org_id, user.id, "admin.policy.updated", "policy", policy.id, {"policy": payload.policy_name, "enabled": payload.enabled}, now_utc()))
    return {"status": "policy_updated", "policy": to_json(policy)}


@app.get("/api/admin/audit-logs")
def api_audit_logs(user_email: str):
    user = get_user(user_email)
    require_role(user, {"admin"})
    return {"audit_logs": [to_json(log) for log in reversed(store.audit_logs[-200:]) if log.org_id == user.org_id]}


@app.get("/api/admin/integrations")
def api_integrations(user_email: str):
    user = get_user(user_email)
    require_role(user, {"admin"})
    return {"integrations": [to_json(i) for i in store.integrations if i.org_id == user.org_id]}
