# Findings - review wave 1 (security, reviewer, compliance) and fix status

Fix wave by backend-agent A + frontend-agent; Manager fixed bell links + notification channel. Re-review pending at time of writing.

| ID | Source | Severity | Finding | Status |
|---|---|---|---|---|
| R-H1 | reviewer | High | CC / PO desk bell notices had no link (entity types rfq, po_desk_handoff unmapped) | fixed (NotificationBell ENTITY_LINK, Manager) |
| R-H2 | reviewer | High | Reopen ignored advance payments on the PO | fixed (reopen_blockers) |
| S-M1 / C-M1 / R-L5 | security, compliance, reviewer | Medium | Vendor chooser (buyer / sender / awarder) could upload or edit the desk PO | fixed (chose_vendor helper on upload, PO-draft routes, papers check) |
| S-M2 | security | Medium | PO Desk View gave write scope on desk POs | fixed (read-only pass on GET/HEAD) |
| S-M3 / C-M8 | security, compliance | Medium | Bank / GST files downloadable without documents permission | fixed |
| S-M4 | security | Medium | Close / reopen vs GRN race (PO row not locked) | fixed (with_for_update after lock_pr) |
| S-M5 | security | Medium | One person could approve both reopen stages; po_desk:create missing in SOD-02 | fixed |
| R-M1 | reviewer | Medium | Desk page showed in-approval PO as Approved | fixed (uses po.approval) |
| R-M2 | reviewer | Medium | PR-line reassign / short-close bypassed handoff guard | fixed |
| R-M3 | reviewer | Medium | PO tracking UI lacked 'approved' stage | fixed |
| C-H1 | compliance | High | Close PO write-off: no value, short reason, any PO | partly: desk POs only, reason >= 10, value in audit on PR/RFQ/PO. **Open:** approval above a value threshold, "reopen closed PO" path - follow-up |
| C-H2 | compliance | High (owner-decided) | Reopen of a Partner-approved PO has no Partner stage | mitigated: Partners get a bell. **Owner to accept or ask for a Partner stage** |
| C-H3 | compliance | High | New-vendor KYC = buyer's file tags only | fixed: PO desk "Papers checked" step gates upload; valid GSTIN required for registered new vendor; new vendor = no approved PO |
| C-M2 | compliance | Medium | Buyer can approve the PO they sourced | **accepted per owner decision "PO approval unchanged"** - owner to confirm |
| C-M3 | compliance | Medium | Desk-typed rate not compared to award | fixed (risk flag in PO approval title) |
| C-M4 | compliance | Medium | Tally PO cancel not recorded | open - follow-up |
| C-M5 | compliance | Medium | Bank proofs emailed; no send audit | fixed (never attached, audit row with recipients/files) |
| C-M6 | compliance | Medium | Audit rows lack old/new values | partly (value + PO entity rows); field-level audit is a follow-up |
| C-M7 | compliance | Medium | Shared vendor document could be deleted | fixed (delete refused) |
| C-M9 | compliance | Medium | Other commitment consumers ignore closed_short_qty | open - follow-up (maintenance/procurement.py, po_reports) |
| S-L1..L6, R-L1..L8, C-L1..L5 | various | Low | ids before auth, mail rate masking, close on non-desk POs, reopen request id, safe_cell, mail_error, files cap, N+1, channel, comments, export audit, GST registration default | mostly fixed; open: export audit row (C-L1), GST registration-type default (C-L2), line_progress "With vendor" wording |

CA/counsel pointers (from compliance): accounting of short-closed / cancelled POs; vendor KYC expectations; HSN/SAC on PO; retention periods; DPDP for proprietor bank documents; field-level audit trail requirement.
