---
doc_id: ERP-COD-006
title: Setup and development: folder guide
category: Code
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, reviewers, new team members
last_verified: 2026-11-26
review_cycle: Monthly
---

# Setup and development: folder guide

## 1. Purpose
This folder tells a developer how to run the Premnathrail Portal on a local machine, where each piece of code lives, which rules every change must follow, and which settings the application reads. It describes the system as it is in the code on 2026-11-26.

## 2. Documents in this folder
| Document | doc_id | Read it when |
|---|---|---|
| [Setup (first run)](setup.md) | ERP-COD-002 | You are installing the portal on a machine for the first time |
| [Development setup (daily work)](development-setup.md) | ERP-COD-003 | You run tests and checks, create a migration, or prepare a push |
| [Project structure](project-structure.md) | ERP-COD-004 | You need to know which folder holds what |
| [Coding standards](coding-standards.md) | ERP-COD-005 | You write or review backend, frontend or database code |
| [Code documentation guide](code-documentation-guide.md) | ERP-COD-001 | You need the shared patterns (guards, scope, approvals, notifications, jobs, documents, numbers, locking) and how to find any class or function |
| [Configuration](configuration.md) | ERP-CFG-001 | You need to know how the application is configured and what is stored where |
| [Environment variables](environment-variables.md) | ERP-CFG-002 | You deploy or run the application and must set variables (names and meaning only) |

## 3. Suggested reading order for a new developer
1. [Setup](setup.md), then run the two dev commands.
2. [Project structure](project-structure.md).
3. [Code documentation guide](code-documentation-guide.md).
4. [Coding standards](coding-standards.md).
5. [Development setup](development-setup.md) before the first push.

## 4. Where the numbers live
Counts that change every week (routes, tables, permissions, jobs, tests, settings) are generated into `docs/12-reference/` and are not copied here: [reference index](../12-reference/README.md), [code reference](../12-reference/code/README.md), [configuration list](../12-reference/configuration.md).

## 5. Rules for this folder
- No secret values, server names, addresses or connection strings. Variables appear by name only.
- Owner decisions are marked "by owner decision on YYYY-MM-DD" and were checked in the code first.
- The R&D calculator pages and formulas are not changed by anyone for any reason, including style or lint clean-ups.

## Open points
- verify: the root `README.md` still shows an older layout (`migrations/`, Python 3.14+, Node.js 24+, PostgreSQL 18+). The code uses `backend/alembic/`, the production image uses Python 3.12 and Node 22. The root file is outside this folder; the owner should align it.

## Related documents
- [Documentation standard](../DOCUMENT_CONTROL.md)
- [Architecture](../01-architecture/architecture.md) · [Deployment](../07-deployment/deployment.md) · [Testing](../08-testing/README.md)
