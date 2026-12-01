# Plan: company flow alignment (phases)

Each phase is its own pipeline run (own folder, own spec, own review wave, own release approval). Nothing is committed or pushed without the owner's explicit yes.

## Principles
1. **Live first.** Phases 1 to 4 touch live modules; phases 5 to 9 touch upcoming modules and start only on the owner's go.
2. **A hard stop is a server-side check** with a real message (reason and how to fix), never a hidden button.
3. **Approvals go through the central approval engine.** Roles only name approvers. Admin is not an approver.
4. **One record per gate.** The gate screen reads the records; it does not copy them.
5. New features get Role & Permissions entries, notification events, tests and docs in the same run.

## Phases
| P | Name | Modules | Size | Migration | Company rule delivered | Depends on |
|---|---|---|---|---|---|---|
| 0 | Decisions D1 to D7, org data check | none (docs, Organization data) | S | no | n/a | owner |
| 1 | PO acknowledgement and delivery commitment, certificate requirement on the PO, long-lead register | Procurement | M | 1 | SOP-PUR-POA, SOP-PUR-LLR | P0; commit of the open PR/Store work |
| 2 | NCR authority and MTC at the gate | Quality, Store | M | 0 or 1 | SOP-QAL-NCR, SOP-PUR-MTC | D6 |
| 3 | Handover and warranty record; packing list and loading record | Service, Project Management, Store dispatch | M | 1 to 2 | SOP-SRV-HWR, SOP-DSP-PKL | P0 |
| 4 | Project gates G0 to G8 with hard-stop checks | Project Management (reads P1 to P3) | L | 1 | all gate stops | P1, P2, P3, D4 |
| 5 | R&D sign-off chain: record type, R&D ID, Prepared / Checked / Approved, maker is not checker, must-be-signed-before | R&D, Organization | L | 1 | R&D sign-off matrix | D2 |
| 6 | Design BOM: units, long-lead, scope, part type, new part from BOM, release checks | Design (upcoming) | L | 1 to 2 | SOP-ENG-BOM | D1 |
| 7 | BOM to material requirement to procurement | Design, Store, Procurement | L | 1 | "no PO against an unreleased BOM" | P1, P6, D3 |
| 8 | Production: drawing release before work, job card fields, production feedback to R&D, design-change decision before final approval | Production (upcoming), R&D, Design | L | 1 to 2 | SOP-PRD-JOB, flowchart loops | P6, D5 |
| 9 | Inspection and test plan, FAT hard stop, final quality approval | Quality | M | 1 | SOP-QAL-ITP | P8 |

## Phase contents and acceptance (short)
- **P1** PO gets vendor acknowledgement (date, reference, file), committed delivery date, 48-hour reminder, "critical" flag, certificate requirement written on the PO itself. Long-lead flag on PR/PO lines, one register with required-on-site date, committed date and slippage, weekly report. Accept: an unacknowledged critical PO shows as a blocker in the PO list; the register closes a line only when received and inspected.
- **P2** NCR use-as-is and repair routed to the Director-Engineering authority (non-delegable); GRN captures heat or batch and certificate; traceability view from heat to batch to issue. Accept: use-as-is cannot complete without that stage; a flagged item cannot be accepted without a certificate (already true at lot decision).
- **P3** Handover record: unit serials, warranty start point from the contract (delivery, dispatch or commissioning), expiry, training attendees, verbal commitments, reminder one month before expiry. Packing list: lines by part number, matches the invoice, loading photos, lashing, seal numbers. Accept: project cannot close without a warranty record; a dispatch cannot be completed without a signed packing list and photos.
- **P4** Gate list per project (G0 spec, G1 ITP, G2 BOM, G3 POs acknowledged, G4 certificates, G5 production, G7, G8), each with checks read from the records above and a sign-off by the approval engine. Gates for upcoming modules show "not applicable until that module is live".
- **P5** Task gets record type and R&D ID; the sign-off chain comes from a matrix table; a task is complete only when signed; maker is not checker; backup signatory rule.
- **P6** Design BOM lines gain qty per unit, units, total (checked), long-lead, scope, placement, part type, line status; a new engineering part can be created from the BOM and is approved by part type before it gets an item code; release needs Purchase and Production confirmation.
- **P7** Released BOM produces the project material requirement against store stock; buy items become PR lines with the item id and long-lead flag; a setting blocks a PO against an unreleased BOM for project PRs.
- **P8** Work order cannot be released without a released drawing; job card carries drawing revision, heat number, welding procedure and welder; production feedback raises a change request to R&D; a "design change or new requirement?" decision sits before final quality approval; Sales leftovers handled per D5.
- **P9** Test plan defined at spec freeze; FAT cannot be scheduled until every plan line is done internally.

## Order and parallelism
P0, then P1, P2, P3 in parallel (disjoint modules: Procurement, Quality and Store, Service and Project Management), then P4. P5 can run beside P4. P6, P7, P8, P9 follow in that order and need the owner's go because those modules are upcoming. The Manager re-chains migrations linearly and checks one alembic head after every wave.

## Cross-cutting
Role & Permissions features per new screen; notification events registered by the Manager; Playwright live check for every UI change; tour configs where CRM UI changes (none planned); a CI workflow is a separate small run.

## Risks
- Uncommitted Procurement and Store work by other sessions overlaps P1; sequence after their commit.
- Approval routes depend on Department "Reports to" data (D7).
- Enforcing hard stops on live flows can block daily work; each stop ships behind a setting with a clear message first.
- Production and Design are upcoming; no live screen may require their data.
