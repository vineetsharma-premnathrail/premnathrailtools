---
doc_id: ERP-SRS-HYD-001
title: Hydraulic and Pneumatic: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Hydraulic and Pneumatic: requirements

## 1. Introduction
These requirements describe the module as built on 2026-11-25. Retired features are listed as constraints (section 3). Proposed work from the re-scope plan is in section 7 and is not a requirement of the current system. *Medium* means hydraulic or pneumatic. See the [glossary](../../00-overview/glossary.md).

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-HYD-001 | The system shall register a system with a unique number (`HYS-` hydraulic, `PNS-` pneumatic, per year) and its ratings: working and maximum pressure, flow, reservoir, prime mover, fluid, filtration, cleanliness target, temperature range. | Must | Module design | `service.generate_system_number`, `routes/systems.py` |
| FR-HYD-002 | The system shall link a system to an ERP machine, a Project / Unit, a plant and an owner. | Must | Module design | `models/system.py` |
| FR-HYD-003 | The system shall keep a component master with code `<CAT>-NNNN`, category ratings, optional Store item link and free label/value specifications. | Must | Module design | `routes/components.py`, `service.generate_component_code` |
| FR-HYD-004 | The system shall keep circuits under revision control: draft, under review, approved, superseded, with letter revisions A, B ... | Must | Module design | `routes/circuits.py`, `access.apply_circuit_approval` |
| FR-HYD-005 | The system shall require an attached drawing before a circuit is submitted and remarks when it is returned. | Must | Module design | `circuits.py` |
| FR-HYD-006 | The system shall let a submitter's circuit be approved only by someone else and supersede the earlier approved revision on approval. | Must | Four-eyes rule | `circuits.py`, approval type default |
| FR-HYD-007 | The system shall allow Raise New Revision from an approved circuit with a change note, only one open revision at a time. | Must | Module design | `circuits.py` |
| FR-HYD-008 | The system shall keep system BOMs with revision letters and lines (component, circuit tag, quantity, UOM) and reject duplicate tags within a BOM. | Must | Module design | `routes/boms.py` |
| FR-HYD-009 | The system shall release a BOM only if it has a line and its linked circuit is approved, lock it, and make the earlier released revision obsolete. | Must | Module design | `access.check_bom_circuit`, `apply_bom_release`, `boms.py` |
| FR-HYD-010 | The system shall send a BOM for release approval through the approval engine, and let an approver release in one step. | Must | Approval design | `boms.py`, `access._bom_decided` |
| FR-HYD-011 | The system shall export a BOM as CSV with a cost total only for users who may see costs. | Should | Module design | `boms.py export_bom_csv` |
| FR-HYD-012 | The system shall run 13 calculation types on the server (10 hydraulic, 3 pneumatic), render the form from `GET /hydraulic/calculations/types`, and recompute saved results from inputs. | Must | Module design | `calculations.py`, `routes/calculations.py` |
| FR-HYD-013 | The system shall record a test with a type, subject (system or component), standard, pressure, hold time, medium, temperatures, tester, witness and readings with optional limits. | Must | Module design | `routes/testing.py`, `models/testing.py` |
| FR-HYD-014 | The system shall judge a reading pass or fail automatically when it has a measured value and a limit. | Must | Module design | `testing.judge_reading` |
| FR-HYD-015 | The system shall let the tester propose a result (pass, fail, conditional), put the test under review, and apply the result when an approver signs it off; return puts it back to In Progress. | Must | Approval design | `testing.py`, `access._test_decided` |
| FR-HYD-016 | The system shall lock a completed test and allow Raise Re-test copying setup and limits into a new planned test. | Must | Module design | `testing.py` |
| FR-HYD-017 | The system shall store system, component, circuit and test documents in SharePoint and lock circuit drawings once the revision is not a draft and test files once completed. | Must | Module design | `routes/documents.py` |
| FR-HYD-018 | The system shall show a dashboard of systems by medium, circuits in review, draft BOMs, component count and tests in the last 30 days with failures. | Should | Module design | `routes/dashboard.py`, `hydraulic/page.tsx` |
| FR-HYD-019 | The system shall limit lists and records to the user's data scope. | Must | RBAC design | `access.py register_scoped` |
| FR-HYD-020 | The system shall reject creating or changing maintenance plans, service records and spare parts with HTTP 410 and keep them readable. | Must | Owner decision 2026-10-07 (rule R5) | `service.raise_retired`, retired routes |
| FR-HYD-021 | The system shall reject non-empty running hours, commissioned-on and location on systems (422). | Must | Owner decision 2026-10-07 | `systems.py _reject_retired_fields` |
| FR-HYD-022 | The system shall let Production merge a released hydraulic BOM into a draft Production BOM when every component is linked to a Store item. | Should | Production design | `production/discipline.py` |
| FR-HYD-023 | The system shall notify approvers of circuits, BOMs and test results, and inform submitters of the outcome. | Should | Notification rules | `access.py`, `core/events/hydraulic.py` |
| FR-HYD-024 | The system shall hide unit costs, line costs and BOM totals from users without the Prices & costs permission. | Must | Permission model | `service.can_see_costs` |
| FR-HYD-025 | The system shall limit which system types a role can create or see by role visibility `hydraulic:systems`. | Should | Role design | `routes/systems.py` `VISIBILITY_KEY` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-HYD-001 | Circuit states: draft > under review > approved > superseded. Return or reject goes back to draft. Only a draft can be edited or have files added or removed. | `circuits.py`, `documents.py` |
| BR-HYD-002 | Review remarks are required when a circuit is returned; a change note is required for a new revision (422). | `circuits.py` |
| BR-HYD-003 | BOM states: draft > under review > released > obsolete. Only a draft BOM can be changed; only a released BOM can be revised; one open draft revision at a time. | `boms.py` |
| BR-HYD-004 | A linked circuit must be on the same system as the BOM and must be approved before release. | `boms.py`, `access.check_bom_circuit` |
| BR-HYD-005 | Tag numbers are unique within a BOM (compared upper-case). | `boms.py _build_items` |
| BR-HYD-006 | A test needs at least one reading with a measured value (or text for visual checks) before sign-off. | `testing._check_completion` |
| BR-HYD-007 | A test cannot be Pass while a reading fails; Conditional needs remarks. | `testing._check_completion` |
| BR-HYD-008 | Test states: planned > in progress > under review > completed. A test under review cannot be edited; completed tests cannot be edited or deleted. | `testing.py` |
| BR-HYD-009 | A test needs a system or a component (or both). | `testing.py` |
| BR-HYD-010 | Working pressure cannot exceed maximum pressure; minimum temperature cannot exceed maximum; rod diameter must be smaller than bore; rated pressure cannot exceed maximum. | `systems.py`, `components.py` |
| BR-HYD-011 | A component on a draft BOM cannot be deleted. | `components.py` |
| BR-HYD-012 | A system with open retired service records cannot be deleted; deleting a system switches off its maintenance plans. | `systems.py delete_system` |
| BR-HYD-013 | Only the document uploader (or admin) can delete a document. | `documents.py` |
| BR-HYD-014 | Numbering is per prefix and year, advisory-locked; revision letters run A to Z then AA. | `service._next_number`, `next_revision` |
| BR-HYD-015 | Admins are never approvers by being admins; with no other holder of the approve permission the request is refused with the permission to grant. | `access.nobody_approves` |
| BR-HYD-016 | Merging a hydraulic BOM into a Production BOM needs status Released, every component with a Store item, and active Store items. | `production/discipline.py` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-HYD-001 | Security | Every router requires the app; tab and feature actions are checked per route; records follow data scope. |
| NFR-HYD-002 | Audit | Every model is registered in the audit trail; soft delete on master and transaction tables. |
| NFR-HYD-003 | Accuracy | Calculation formulas live on the server only; saved results are recomputed, never trusted from the browser. |
| NFR-HYD-004 | Usability | Errors give reason and fix; units follow the medium (L/min vs Nl/min; ISO 4406 vs ISO 8573-1 hints). |
| NFR-HYD-005 | Integrity | Number series use advisory locks on PostgreSQL; BOM and test row locks on update. |
| NFR-HYD-006 | Reliability | Storage not configured returns 503 with the administrator action. |
| NFR-HYD-007 | Maintainability | Retired features fail with one shared message (`RETIRED_DETAIL`) naming where to go instead. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-HYD-005 | A draft circuit with no drawing | The user clicks Submit for Review | The button is disabled with "Upload the circuit diagram first"; the API answers 400 "Upload the circuit diagram (PDF, image or CAD file) before submitting it for review - reviewers need something to check." |
| FR-HYD-006 | Circuit submitted by user A | A approves | 403 "You submitted this circuit, so someone else has to approve it (four-eyes check)..." |
| FR-HYD-009 | A BOM whose circuit is under review | An approver releases it | 409 "<circuit> Rev <x> is under review - get the circuit approved (or link the approved revision) before releasing this BOM." |
| FR-HYD-014 | Reading with min 0, max 2 and measured 3 | The test is saved | The reading is marked Fail automatically |
| FR-HYD-015 | Test with a failing reading | The user submits Pass | 400 "Can't mark the test passed - reading(s) ... are outside their limits. Mark it Failed, or Conditional with remarks explaining the concession." |
| FR-HYD-020 | Any maintenance plan or service record | A user tries to create or complete one | 410 "Hydraulic <what> are retired (plan rule R5) - existing records stay readable but can't be created or changed. Log customer RRV service in Service & Commissioning > Service Requests; ..." |
| FR-HYD-021 | A system | A request sets running hours above zero | 422 "Running hours and plant location are no longer tracked ..." |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file under `backend/app/tests/`) |
|---|---|---|---|
| FR-HYD-001, 002 | Workflows 2.1 | Systems; `/hydraulic/systems*` | `test_hydraulic.py`, `test_hydraulic_access_rules.py` |
| FR-HYD-003 | 2.2 | Components | `test_hydraulic.py` |
| FR-HYD-004 to 007 | 2.3 | Circuits; `/hydraulic/circuits*` | `test_hydraulic.py`, `test_hydraulic_central_authz.py`, `test_cov_hydraulic_flows.py` |
| FR-HYD-008 to 011 | 2.4 | BOM; `/hydraulic/boms*` | `test_hydraulic.py`, `test_hydraulic_central_authz.py` |
| FR-HYD-012 | 2.5 | Calculations; `/hydraulic/calculations*` | `test_cov_hydraulic_calculations.py`, `test_hydraulic.py` |
| FR-HYD-013 to 016 | 2.6 | Testing; `/hydraulic/tests*` | `test_hydraulic.py`, `test_cov_hydraulic_flows.py` |
| FR-HYD-019, NFR-HYD-001 | all | all routes | `test_hydraulic_access_rules.py`, `test_idor_design_hydraulic.py` |
| FR-HYD-020, 021 | 2.7 | retired routes | `test_hydraulic.py` (`test_retired_maintenance_service_spares_writes_return_410`) |
| FR-HYD-025 | 2.1 | System form | `test_assignee_rules_design_electrical_hydraulic.py` (owner and tester rules); verify: visibility test |
| FR-HYD-022 | 2.8 | Production BOM merge | `test_pp_bom_routing_wave2.py`, `test_visibility_production.py` |

## 7. Proposed, not built (from the re-scope plan)
Source: [rescope-plan.md](rescope-plan.md); decisions dated 2026-10-07 (discipline heads release their drawings; export and drop of maintenance, service, spares and running hours).
- Pneumatic as its own app key with its own sidebar entry, permission rows and numbering `PNS` / `PTST` / `PBOM` (numbers already exist).
- System status Active / Obsolete; progress derived from evidence.
- Tests per vehicle (`rrv_build_id`), required test lists, QC witness for conditional results.
- Circuits and BOMs moved to the Design register and the shared BOM tables; components replaced by Item Master items.
- RRV Build stage split into Hydraulic and Pneumatic Installation with a signed checklist.
- Reports and Settings tabs; final drop of retired tables after export.

## Open points
- verify: whether the rest of `test_hydraulic.py` still asserts the old service-record flow (the old overview said 16 tests including a Store issue chain).
- Owner decision needed: continue the re-scope or freeze the module as is.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Hydraulic API](../../12-reference/api/hydraulic.md) · [Permissions](../../12-reference/permissions.md)
