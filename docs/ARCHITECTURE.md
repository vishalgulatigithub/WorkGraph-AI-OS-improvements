# Architecture

```text
Jira/GitHub/Slack/Calendar/Docs/CI
        |
        v
Connector Layer
        |
        v
Webhook/Event Ingestion
        |
        v
Dedup + Normalization + Entity Resolution
        |
        v
AI Orchestrator
   |--------- Task Extractor
   |--------- Proof Builder
   |--------- Decision Memory
   |--------- Blocker Detector
   |--------- Conflict Detector
   |--------- Workload Health
   |--------- Standup Generator
   |--------- Risk Map
   |--------- Backpressure Map
   |--------- Reliability Monitor
        |
        v
Permission + Privacy Guard
        |
        v
Employee / Manager / Leadership / Admin Dashboard
```

## Production Upgrade Path

Local starter uses in-memory storage for zero-friction running.

Production replacement:

- PostgreSQL + SQLAlchemy + Alembic
- Redis for cache/rate limiting
- Kafka/Redpanda for event streaming
- Temporal/Celery for workflows
- Neo4j/ArangoDB for WorkGraph
- OpenSearch for enterprise search
- pgvector/Milvus for semantic memory
- S3/GCS for raw payload archive
- OpenTelemetry + Prometheus + Grafana
- Vault/AWS Secrets Manager
- Kubernetes + Helm
