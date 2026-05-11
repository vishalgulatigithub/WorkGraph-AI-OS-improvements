# Security and Privacy

Implemented in starter:

- RBAC
- ABAC-style policy checks
- Consent state per integration
- Permission checked on AI output
- Privacy redaction for manager/leadership raw timeline
- Admin audit logs
- Unsupported claim blocking
- Risky people-judgment language blocking
- User feedback loop

Production additions:

- Real OAuth scopes
- SAML SSO
- SCIM provisioning
- Tenant-isolated PostgreSQL schemas or row-level security
- Encryption at rest and in transit
- Secrets manager
- Rate limiting
- Webhook signature validation
- SOC2-ready audit exports
