---
doc_id: ERP-AUD-002
title: Controls and segregation of duties
category: Audit and compliance
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Auditors, finance and HR leads, administrators
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Controls and segregation of duties

## 1. Purpose
This document explains the controls that keep one person from raising, approving and paying the same item: the approval engine (maker-checker), the coded segregation-of-duties rules, roles and grants, and Partner approvals. It also lists where the controls have known gaps.

## 2. Control layers
| Layer | What it does | Where |
|---|---|---|
| Permission tick | A person can only do what a role or grant allows; no tick means refusal | [Permission matrix](../04-security/permission-matrix.md) |
| Data scope | A person sees and changes only their records unless widened | `app/core/data_scope.py` |
| Approval engine | Documents wait for a named approver before they post or release | `organization/services/approval_engine.py` |
| Segregation-of-duties rules | A role assignment that would give one person both sides of a risky pair is blocked or must be justified | `app/core/sod_rules.py`, `main/services/grc.py` |
| Period and year lock | Postings outside open periods are refused | `accounts/services/fiscal.py` |
| Audit trail | Every decision and change is recorded | [Audit trail](audit-trail.md) |

## 3. Approval engine rules
The generated list of document types, default stages and settings is [Approval types](../12-reference/approval-types.md). Do not copy numbers from it into other documents.

| Rule | Behaviour |
|---|---|
| One workflow per document type | An admin edits stages in Organization > Approval Workflows. Roles only name approvers; the workflow decides the order. |
| Starts off | Every workflow is off until an admin switches it on (owner decision 2026-11-07). While a document type's workflow is off, the requester is recorded as the approver. **Auditor action: check which workflows are on.** |
| Four-eyes | With self-approval off (default for most types), the requester and anyone passed as the preparer are removed from the approver list. If nobody else in a stage holds the needed permission, the stage stays pending; an admin can reassign it. |
| Distinct approvers | Some types (for example engineering releases and service contracts) require different people at different stages. |
| Permission required | Most types also require the approver to hold the approve permission of that document's tab. |
| Partners | A stage can name a Partner. `is_partner` is set only in Company Info > Partners and is the top level of approval, escalation and signatory (owner decision). |
| Admin is not an approver | Being admin never lets a person decide a step (owner decision 2026-11-04). Admin can **Reassign approver** to another person, not to themselves. |
| Locking | The workflow row and the step row are locked while a decision is saved, so two approvers cannot both decide the same step. |
| Comment | Rejection needs a reason. Some types need a comment to approve. |
| Delegation and escalation | Decisions made by a delegate, by escalation or by an admin reassignment are marked as such in the history. |
| Email decision | Approve or reject from the approval email (72-hour link, one step, one person) goes through the same engine ([Authentication and sessions](../04-security/authentication-and-sessions.md)). |
| Save-time check | When an admin edits a workflow, the editor warns or blocks if the editor newly names themselves as approver through a named-user rule. |

## 4. Maker-checker examples
| Document | Control | Status |
|---|---|---|
| Manual journal | Approval engine; the maker is excluded on the module's post route; the post-on-approval action carries the maker id | Present. The engine path does not always exclude the maker when someone else submits (review theme 8) |
| Purchase invoice, payment voucher, payment run | Approval engine with Finance approver then Partner for final approval; high-risk rule SOD-04 stops invoice entry plus payment | Present with gaps: payment runs and bank-statement booking bypass the voucher approval (review theme 9) |
| Purchase order | Approvers fixed in Settings; picked approvers all approve and any one Partner | Present. Amendment workflow can start off (review theme 9) |
| Purchase requisition | Approval engine; requester self-approval waived for PR by owner decision C-02 (2026-09-30) | Accepted by owner |
| Stock adjustment | Approval engine; SOD-09 warns | Present |
| Quotation (CRM) | BD Head, Director, Partner; the maker is excluded | Present |
| Engineering releases | Check then approval by different people | Present; some change-request steps lack a maker check (review theme 8) |
| Leave, expense, travel, overtime | Reporting manager | Present; department "Reports to" is the approval chain |

## 5. Segregation-of-duties rules
Rules are coded in `core/sod_rules.py` and are not editable by admins. A rule fires when one person holds at least one permission from side A and at least one from side B. Every id must exist in the permission registry (a test fails otherwise).

| Rule | Risk | Pair (plain words) |
|---|---|---|
| SOD-01 | High | Maintain the vendor master and post or approve vendor payments |
| SOD-02 | High | Create or edit purchase orders and post or approve goods receipts |
| SOD-03 | High | Create and approve journal vouchers |
| SOD-04 | High | Create purchase invoices and post or approve vendor payments |
| SOD-05 | High | Edit roles or user access and approve journals or payments |
| SOD-06 | Medium | Create and approve purchase requisitions |
| SOD-07 | Medium | Create journal vouchers and open or close periods |
| SOD-09 | Medium | Create and approve stock adjustments |
| SOD-10 | Medium | Create sales invoices and approve receipts or payments |

SOD-08 is not defined in the code (numbering gap, no rule).

Behaviour:
- **High** risk: assigning the conflict is refused with a plain message unless a mitigation reason is entered (who checks their work, and until when). The reason is stored, the change is audited, and every Partner is notified ("SoD risk accepted").
- **Medium** risk: the assignment passes with a warning.
- Admins hold every permission by design and are reported separately as the emergency account, not as violations.
- The Access Risk (SoD) screen shows the conflicts per person and per role, lets an editor preview a role change, and lists accepted mitigations.

## 6. Roles and grants
| Concept | Rule |
|---|---|
| Roles | Created in Organization > Role & Permissions. A person can hold several; authority is the union. A default role applies to everyone. |
| Extra grants | Single permissions given to one person on top of roles. Shown as "Extra permissions". |
| Time-boxed access | Roles and extra grants can carry valid-from and valid-to dates; a daily job removes expired ones and tells the person and the admins. |
| Data scope and edit scope | Set per module on the role, widest of active roles wins |
| Flags | `is_partner`, director and approver flags only route approvals; they do not grant access (owner decision 2026-11-14) |
| One admin | The portal admin is named in the server setting `PORTAL_ADMIN_EMAIL` |

## 7. Known control gaps (from the 2026-11-25 review)
The table links themes to the review summary ([ERP-SEC-004](../04-security/security-review-2026-11.md)).

| Control | Gap | Theme |
|---|---|---|
| Maker-checker | Some finance and engineering documents let the maker decide when someone else submits | 8 |
| Money without approval | Payment runs, bank-statement booking, credit release amount, amended orders | 9 |
| "Not yourself" rules | Edits to department head, manager, plant assignment, workflow approvers | 6 |
| Scope | Several screens ignore plant or buyer scope | 4, 5, 7 |
| Production settings | Workflows start off; idle timeout and session cap default off | check |

## Open points
- verify: which approval workflows are switched on in production (needs a read of the workflow table).
- verify: the date and wording of owner decision C-02 (PR self-approval); the review cites 2026-09-30.
- Proposal: a document-level segregation-of-duties report (for example PO uploader equals GRN creator) as the review suggests.

## Related documents
- [Approval types (generated)](../12-reference/approval-types.md) · [Permission catalogue (generated)](../12-reference/permissions.md)
- [Access review and governance](access-review-and-grc.md) · [Audit trail](audit-trail.md) · [Compliance register](compliance-register.md)
- [Permission matrix](../04-security/permission-matrix.md) · [Security review 2026-11](../04-security/security-review-2026-11.md)
