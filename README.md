# WorkGraph AI OS Enterprise Build

A runnable, responsive, robust full-stack starter for:

> Enterprise Execution Intelligence with Privacy-Safe AI

This build implements the roadmap:

## Phase 1 MVP

- Login/demo identity switcher
- Organization setup
- User model
- Jira/GitHub/Slack/Calendar mock connectors
- Event ingestion
- Task extraction
- Employee dashboard
- AI standup generator

## Phase 2 WorkGraph + Proof Timeline

- WorkGraph relationships
- Timeline page/API
- Evidence linking
- Task confidence score
- Deduplication
- Entity resolution

## Phase 3 Manager Intelligence

- Manager dashboard
- Team blockers
- Workload distribution
- Privacy-preserving summaries
- Aggregated productivity insights
- Team standup

## Phase 4 Conflict + Risk Intelligence

- AI conflict detector
- Enterprise risk map
- Causal risk chain
- Delivery-risk scoring
- Project health dashboard

## Phase 5 Enterprise Scale Scaffold

- RBAC
- ABAC-style policy checks
- Multi-tenant-ready org model
- Audit logs
- Admin policy engine
- SAML/SCIM placeholders
- Monitoring/reliability endpoint
- Kafka/Kubernetes/Temporal-ready architecture docs

## Unique Research Features

- Evidence-First AI
- WorkGraph Memory
- Conflict-Aware Task Intelligence
- Privacy-Preserving Manager View
- Causal Risk Engine
- AI Standup Honesty Score
- Workload Health Index
- Organizational Backpressure Map
- Decision Memory
- AI Reliability Monitor
- AI Evaluation Metrics

## Run Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Open:

```text
http://localhost:8000/docs
```

## Run Frontend

```powershell
cd frontend
npm install --legacy-peer-deps
npm run dev
```

Open:

```text
http://localhost:3000
```

## Demo Flow

1. Run backend.
2. Run frontend.
3. Open `http://localhost:3000`
4. Click **Seed Enterprise Data**
5. Explore:
   - Employee dashboard
   - Manager dashboard
   - Leadership dashboard
   - Proof timeline
   - WorkGraph
   - Conflicts
   - Risk map
   - Backpressure map
   - Decision memory
   - AI reliability
   - Admin policies

## Demo Users

```text
vishal@demo.com      employee
manager@demo.com     manager
cto@demo.com         leadership
admin@demo.com       admin
```

## Important

This platform intentionally avoids:
- hidden monitoring
- screen recording
- keystroke logging
- private message spying
- unconsented tracking
- individual burnout diagnosis labels

It is built for permissioned, explainable, evidence-backed enterprise insights.
