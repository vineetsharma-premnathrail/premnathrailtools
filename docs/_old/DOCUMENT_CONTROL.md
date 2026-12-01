---
doc_id: ERP-GOV-001
title: Documentation standard and document control
category: Governance
status: Current
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Everyone who writes or reviews documentation
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Documentation standard and document control

## 1. Purpose
This standard keeps the Premnathrail Portal documentation complete, accurate and uniform. It defines what is documented, where it lives, how each document is identified and reviewed, and the weekly (Friday) update cycle.

**Owner:** Vineet Sharma, Project Lead / Product and Technical Owner. **Final approver:** the project sponsor named in the Project Charter.

## 2. Principles
1. **Verified facts only.** A statement is written only after it was checked in the code or the running system. Anything unchecked is marked `verify:` and listed in the document's "Open points".
2. **Generated where possible.** Numbers that can drift (routes, tables, permissions, jobs, settings) live in `12-reference/`, generated from the code every Friday. Narrative documents link to them instead of copying them.
3. **One home per fact.** Link, do not duplicate.
4. **Safe to share.** No passwords, tokens, connection strings, IP addresses or server names that are not public. No attack steps in general documents. Security findings are stored in summarised form only (see `04-security`).
5. **Plain business language** in user-facing documents; no SAP names or transaction codes in any user-visible text.
6. **History is Git.** Do not keep "old copy" files. A superseded document gets a status of `Deprecated` and a pointer to its replacement.
7. **Decisions are never overwritten.** A new decision is a new ADR that supersedes the old one (`11-decisions`).

## 3. Folder map
| Folder | Content | Type |
|---|---|---|
| `00-overview` | Project overview, objectives and scope, charter, BRD, PRD, SRS, roles and stakeholders, glossary | Stable |
| `01-architecture` | System architecture, HLD, LLD, deployment view, performance and scalability | Living |
| `02-modules/<module>` | Per module: overview, requirements (SRS), workflows, inputs and outputs | Living |
| `03-database` | Database design narrative, data model, conventions, migrations policy | Living |
| `04-security` | Security architecture, permission model, threat model, security review summary | Living |
| `05-integration` | Microsoft Graph, SharePoint, Teams, email, mobile and desktop apps | Living |
| `06-setup-and-development` | Developer setup, coding standards, project structure, configuration | Living |
| `07-deployment` | Deployment, Docker, CI/CD, server configuration, backup and restore | Living |
| `08-testing` | Test strategy, QA process, UAT, defect management | Living |
| `09-operations` | Runbooks, monitoring, disaster recovery, maintenance, troubleshooting, error handling, change log | Living |
| `10-user-and-admin` | User manual, administrator manual, FAQ | Living |
| `11-decisions` | Architecture decision records | Stable |
| `12-reference` | Generated reference (API, database dictionary, permissions, jobs, settings, code, tests) | **Generated** |
| `13-ui-ux` | Design system, interaction rules, UX patterns, accessibility | Living |
| `14-audit-compliance` | Audit trail, controls, segregation of duties, statutory and data-protection compliance | Living |
| `15-api` | API guide: conventions, authentication, errors, idempotency, record references | Living |
| `releases` | One file per released version | Stable |
| `_tools`, `_templates` | Generators, checkers, templates | Tooling |

`agent-runs/` holds working records of past requirements (evidence archive, not controlled documents). `old_docs/` (repository root) is legacy material: content is migrated only after verification.

## 4. Document identity
Every controlled document starts with a YAML header:

```yaml
---
doc_id: ERP-<CAT>-<NNN>
title: <document title>
category: <category>
status: Draft | Current | Needs review | Deprecated
version: <major.minor>
owner: <person or role>
audience: <who should read it>
last_verified: YYYY-MM-DD
review_cycle: Weekly | Monthly | Quarterly | On change
---
```

**Category codes:** `OVR` overview, `SRS` requirements, `ARC` architecture, `MOD` module, `WF` workflow, `IO` input/output, `DB` database, `API` API, `UX` UI/UX, `COD` code, `CFG` configuration, `SEC` security, `QA` testing, `DEP` deployment, `USR` manual, `ERR` error handling, `BCP` backup and recovery, `CHG` change log, `TRB` troubleshooting, `MNT` maintenance, `INT` integration, `PRF` performance, `AUD` audit and compliance, `ADR` decision, `REF` reference, `GOV` governance.

**Numbering:** module documents use the module code in the number, for example `ERP-MOD-STO-001` (Store overview), `ERP-SRS-STO-001`, `ERP-WF-STO-001`, `ERP-IO-STO-001`. Cross-cutting documents use `ERP-<CAT>-<NNN>`.

**Version:** minor for corrections and additions, major when the described behaviour or scope changes. The detailed history is in Git; the weekly summary is in `09-operations/changelog.md`.

**Status meaning:** `Draft` written but not yet reviewed by the owner; `Current` reviewed and verified on `last_verified`; `Needs review` past its review cycle or the code changed; `Deprecated` replaced (the header names the replacement).

## 5. Review cycles
| Cycle | Applies to |
|---|---|
| Weekly (Friday) | Generated reference, change log, known issues, backup status |
| Monthly | Module documents, runbooks, test inventory narrative |
| Quarterly | Architecture, security, disaster recovery, compliance, performance |
| On change | Project scope, ADRs, charter |

## 6. Standard module document set
Each module folder `02-modules/<module>/` contains:
| File | Content | Template |
|---|---|---|
| `overview.md` | Purpose, place in the core business flow, screens, roles, dependencies, links to generated API and database reference | `_templates/module-overview.md` |
| `requirements.md` | Functional and non-functional requirements with identifiers, business rules, acceptance criteria | `_templates/module-requirements.md` |
| `workflows.md` | Business processes step by step: actor, action, system response, states, approvals, exceptions | `_templates/module-workflow.md` |
| `io.md` | Inputs (forms, fields, validations, imports), outputs (documents, reports, exports, notifications, emails) | `_templates/module-io.md` |

Requirement identifiers: `FR-<MOD>-NNN` (functional), `NFR-<MOD>-NNN` (non-functional), `BR-<MOD>-NNN` (business rule). Identifiers are never reused.

## 7. Writing standard
- Short sentences, active voice, defined terms (see `00-overview/glossary.md`).
- Field, button and screen names exactly as in the application.
- Dates `YYYY-MM-DD`; time zone stated when it matters (IST).
- Tables for facts, numbered lists for procedures, one idea per paragraph.
- Diagrams in Mermaid (rendered by Git hosting and by the PDF pack); every diagram has a caption and a text equivalent in a table.
- Language: English for controlled documents. User-facing help may add Hindi on request.
- Every document ends with **Open points** (`verify:` items) and **Related documents**.

## 8. Weekly update cycle (every Friday)
The full procedure is in `09-operations/weekly-documentation-update.md`. In short:
1. Run `python docs/_tools/refresh.py` (regenerates `12-reference`, drafts the weekly change-log entry from Git, rebuilds `INDEX.md`, runs the checks).
2. Review the weekly draft, move accepted items into `09-operations/changelog.md`, and cut a release note if a version shipped.
3. For every module touched this week, update its four module documents and `last_verified`.
4. Fix everything the checker reports (links, headers, secrets, wording, stale documents).
5. Rebuild the PDF pack if a distributable copy is needed.
6. Commit documentation files by explicit path. Documentation changes ride with a normal push; they are never pushed on their own to production without the owner's approval.

## 9. Roles
| Role | Responsibility |
|---|---|
| Owner (Project Lead) | Approves structure, signs off `Current` status, decides open points |
| Module author | Keeps the module document set accurate when the module changes |
| Reviewer | Checks facts against the code before status becomes `Current` |
| Automation | Generates reference, builds the index, runs the checker |

## 10. Quality checklist (before a document is `Current`)
- [ ] Header complete and `last_verified` is today.
- [ ] Every claim verified in code or the running system; unknowns marked `verify:`.
- [ ] No secrets, addresses or tokens; no SAP wording in user-visible text.
- [ ] Links resolve; generated reference is linked, not copied.
- [ ] Open points and related documents listed.

## Related documents
- `README.md` (folder map), `INDEX.md` (all documents), `09-operations/weekly-documentation-update.md`, `_tools/README.md`.
