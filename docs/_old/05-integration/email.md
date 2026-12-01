---
doc_id: ERP-INT-005
title: Email integration
category: Integration
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, IT administrators, module owners
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Email integration

## 1. Purpose
The portal sends e-mail for approvals, reminders, notifications, vendor requests and sign-in help. It does not use SMTP. Every e-mail is sent through Microsoft Graph `sendMail` using the application's own token, so there is no mail password in the portal. Code: `backend/app/utils/email.py` (core sender and the service, purchase and R&D mails), `backend/app/core/notify_rules.py`, `backend/app/modules/organization/services/approval_mail.py`, `backend/app/modules/p2p/rfq_mail.py`, `backend/app/modules/main/services/app_lock.py`.

## 2. How a mail is sent
```mermaid
flowchart LR
  EV[Business event or job] --> Q[Queued until the database commit]
  Q --> TP[Background thread pool]
  TP --> TK[App-only Graph token]
  TK --> SM[Graph sendMail from a mailbox]
  SM --> RC[Recipient]
  SM -->|failure| LG[Log line, audit note on the record]
```
*Figure 1. Mail path.*

| Item | Fact |
|---|---|
| API | `POST https://graph.microsoft.com/v1.0/users/{sender}/sendMail`, `saveToSentItems: true` |
| Token | Application token (client credentials); see [microsoft-graph.md](microsoft-graph.md) |
| Time-out | 20 seconds per mail |
| Format | HTML body with the company logo embedded as an inline picture (no remote image); optional file attachments |
| Escaping | User-entered text is HTML-escaped before it goes into a mail |
| Return value | The sender returns success or the reason (`Graph token error`, `Graph error <status>: <first 300 characters>`, `Request error`) |
| After commit | Approval and notification mails are queued on the database session and sent only after it commits; a rolled-back action sends nothing |
| Pools | Notification mails use the 8-thread pool in `utils/notifications.py`; approval mails use their own 4-thread pool |
| Failure | Never rolls back the business change. Some mails write an audit row `email_failed` on the record; the rest only log |

## 3. Mailboxes
The application can send as any mailbox it is allowed to (an Exchange application-access policy may limit this, verify). Addresses come from configuration, never from code.

| Variable | Use |
|---|---|
| `SENDER_EMAIL` | Default sender (shared service mailbox) |
| `TEAM_EMAIL` | Internal service-team notice for new and closed service requests |
| `PURCHASE_EMAIL` | Purchase team address (verify where it is used) |
| `RND_EMAIL` | R&D team address for new requirements |
| `APP_BASE_URL` | Public portal address used in links inside mails |

Mails sent from a person's own mailbox: the R&D requirement mail goes from the person who pressed Send; RFQ mails go from the buyer's own mailbox so they sit in the buyer's Sent Items and vendor replies reach the buyer. If the person's address is missing, the code falls back to `SENDER_EMAIL` for the R&D mail.

## 4. Mail catalogue
| Mail | Trigger | To | Sender | Notes | Source |
|---|---|---|---|---|---|
| Service request created or closed (customer) | Service request status | Customer contact on the request | `SENDER_EMAIL` | Audit row `email_sent` or `email_failed` | `send_client_sr_email` |
| Service request created or closed (team) | Same | `TEAM_EMAIL` | `SENDER_EMAIL` | Priority badge | `send_team_sr_notification` |
| Purchase request raised from a service request | Materials tab action | Purchase recipients chosen by the route | `SENDER_EMAIL` | Lists materials | `send_purchase_requisition_email` |
| Purchase request approval needed | PR created | Assigned approver | `SENDER_EMAIL` | Full PR and lines inline | `send_p2p_pr_approval_email` |
| Purchase order approval needed | PO raised | PO approver | `SENDER_EMAIL` | Full PO and lines inline | `send_p2p_po_approval_email` |
| Purchase order overdue | Daily job, 08:30 IST | Buyer | `SENDER_EMAIL` | One mail per PO per day while overdue | `send_po_overdue_email` |
| New requirement for R&D | Requirement sent to R&D | `RND_EMAIL` | The person who sent it | "Open & Accept" button; accepting is done in the portal after sign-in; reference documents as signed links | `send_technical_offer_request_email` |
| Request for quotation | Buyer sends RFQ | Vendor | The buyer's own mailbox | Reply-to the buyer | `p2p/rfq_mail.py` |
| Approval request (all modules) | A step becomes someone's turn: first stage, next stage, hand-over, escalation, delegate | The approver | `SENDER_EMAIL` | Details plus Approve and Reject buttons | `approval_mail.py` |
| Role and module notifications | Event with the e-mail channel ticked | Role members or listed people, plus extra addresses | `SENDER_EMAIL` | Subject starts with a module tag | `notify_rules._send_emails`, `utils/notifications.py` |
| App password reset | "Forgot app password" | The user's own mailbox | `SENDER_EMAIL` | One-time temporary password, valid 15 minutes, resend after 120 seconds | `services/app_lock.py` |
| Scheduled reminders | Jobs listed in [scheduled jobs](../12-reference/scheduled-jobs.md) | Assignees and owners | `SENDER_EMAIL` | Reminders de-duplicate per recipient and day | `backend/app/tasks` |

verify: the complete list of senders after the module work of November 2026; the catalogue above lists the senders found by searching for `_send_graph_mail`.

## 5. Approval links
- Each approval mail carries two buttons. A button opens a confirm page at `/api/v1/approvals/email?t=<token>`; the decision is taken only when the approver presses Confirm there (a POST). A link that approved on opening would be approved by mail scanners.
- The token is signed with `SECRET_KEY`, names one approval step and one person, and is valid for 72 hours. It needs no portal sign-in (owner decision 2026-10-27).
- The link stops working by itself once the step is decided, moved, skipped or the request is cancelled. The decision goes through the central approval engine, so four-eyes, permissions, audit and the next stage's mail apply exactly as in the portal.
- The route is public in the security middleware by exact path; the token in the query is removed before injection scanning and not logged.

## 6. Content rules
- Plain business words; no SAP words or transaction codes in any mail.
- Mails about generated business documents point users to the Word document in the portal; PDF is secondary.
- Page links in mails use the signed record references, never raw ids (verify in each mail builder).

## 7. Failure handling and operations
| Situation | Behaviour |
|---|---|
| `SENDER_EMAIL` not set | The mail is skipped and a warning is logged (`Notification '<title>' not emailed: SENDER_EMAIL is not set`) |
| Graph unreachable | `Graph token error` or `Request error` is logged or written to the audit trail; the business action stays saved |
| Graph refuses (permission, mailbox) | `Graph error <status>` with the first 300 characters of Graph's reply |
| Recipient has no e-mail | Mail skipped silently for that person |
| Same mail twice | Not prevented in general; reminders de-duplicate per day |

Troubleshooting order: check `SENDER_EMAIL`, the application's `Mail.Send` consent in Entra, the mailbox exists, the audit trail of the record, then the server log.

## Open points
- verify: Exchange policy on which mailboxes the application may send as (matters for per-person senders).
- verify: where `PURCHASE_EMAIL` is used, and the sender mailbox of approval mails and scheduled reminder mails (the catalogue assumes `SENDER_EMAIL`).
- verify: whether any mail is sent in bulk without a limit (Graph throttling is not handled by a retry).
- verify: mail builders use signed record references in links.
- No retry or queue table exists; a failed mail is lost except for the log or audit note. Decide whether a retry is wanted.

## Related documents
- [Microsoft Graph](microsoft-graph.md), [Teams](teams.md), [Integration catalogue](integration-catalogue.md)
- [Notification events](../12-reference/notification-events.md), [Approval types](../12-reference/approval-types.md), [Scheduled jobs](../12-reference/scheduled-jobs.md)
- [Architecture](../01-architecture/architecture.md)
