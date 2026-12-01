---
doc_id: ERP-QA-005
title: Testing: folder guide
category: Testing
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, reviewers, QA, business testers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Testing: folder guide

This folder holds the test strategy, the QA and release gate, user acceptance testing and defect management for the Premnathrail Portal.

| Document | doc_id | Read it to |
|---|---|---|
| [Test plan](test-plan.md) | ERP-QA-001 | See levels, tools, environments, test data, entry and exit criteria |
| [QA process](qa-process.md) | ERP-QA-002 | Check definition of done, review checklist, regression pack, UI, accessibility and security checks, release gate |
| [UAT](uat.md) | ERP-QA-003 | Run business acceptance by core-flow stage and sign off |
| [Bug tracking](bug-tracking.md) | ERP-QA-004 | Report, triage and close defects; severity and priority |

Related: the generated [Testing inventory](../12-reference/testing-inventory.md) (test counts per area, rebuilt every Friday), [Release process](../07-deployment/release-process.md), [CI/CD](../07-deployment/ci-cd.md).

Quick start for a developer: run the narrow test file for your change, then `ruff` (F821, py312), `npx tsc --noEmit`, `npm run test:ui`; then the release gate in the QA process.

## Open points
- verify: where signed UAT records and the defect register are kept (see UAT and Bug tracking).

## Related documents
[Documentation standard](../DOCUMENT_CONTROL.md) · [Deployment folder guide](../07-deployment/README.md)
