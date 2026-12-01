---
doc_id: ERP-API-002
title: API documentation: index
category: API
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, integrators, security reviewers
last_verified: 2026-11-26
review_cycle: Quarterly
---

# API documentation

| Document | Content |
|---|---|
| [API guide](api-guide.md) (ERP-API-001) | Base path, authentication, CSRF origin check, errors and status codes, idempotency, optimistic locking, signed record references, pagination, files, rate limits, versioning proposal, examples |
| [API reference (generated)](../12-reference/api/README.md) | Every endpoint per area with its access guards and request and response models. Refreshed every Friday from the route table. |

The reference answers "what endpoints exist". The guide answers "how do I call them correctly and what do the errors mean". On non-production environments the interactive `/docs` page also exists; it is switched off in production.

## Open points
- See the open points in the [API guide](api-guide.md).

## Related documents
- [Database documentation](../03-database/README.md) · [Security](../04-security/security.md) · [Permissions (generated)](../12-reference/permissions.md)
