---
doc_id: ERP-INT-008
title: Integration folder guide
category: Integration
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, IT administrators
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Integration

This folder describes everything outside the portal's own code that it talks to or that talks to it: Microsoft Entra ID and Graph, SharePoint, e-mail, Teams, the Android app and the Windows app. No secret values, tenant or client identifiers appear; configuration is named only.

## Contents
| Document | doc_id | Read it for |
|---|---|---|
| [integration-catalogue.md](integration-catalogue.md) | ERP-INT-001 | One table of all external systems and clients |
| [microsoft-graph.md](microsoft-graph.md) | ERP-INT-002 | Entra sign-in, Graph identities, calls, permissions, directory sync |
| [sharepoint.md](sharepoint.md) | ERP-INT-003 | File storage, upload paths and limits, managed Word documents, signed share links |
| [teams.md](teams.md) | ERP-INT-004 | Teams tab, silent and popup sign-in, activity alerts, packaging |
| [email.md](email.md) | ERP-INT-005 | Mail sending, mailboxes, mail catalogue, approval links |
| [mobile-app.md](mobile-app.md) | ERP-INT-006 | Android app: sign-in, update mechanism, limits |
| [desktop-app.md](desktop-app.md) | ERP-INT-007 | Windows shell: link handling, distribution, limits |

## When to update
Update the matching document and the catalogue when: a Graph endpoint or permission changes; upload limits or file rules change; sign-in changes; a mail type or mailbox is added; the Teams manifest or alert behaviour changes; a mobile or desktop release process changes; a new external system is connected. Review quarterly.

## Open points
- verify: Entra consent state, secret expiry and system owners (see the catalogue).

## Related documents
- [Architecture](../01-architecture/README.md), [Security](../04-security/security.md), [Deployment](../07-deployment/deployment.md)
