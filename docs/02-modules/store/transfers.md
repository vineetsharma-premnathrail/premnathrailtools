---
doc_id: ERP-MOD-STO-005
title: Store - Stock transfers, in-transit stock and GST on transfers
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Store team, store managers, Finance team, developers, administrators
last_verified: 2026-11-28
review_cycle: Monthly
source_commit: ff742397 plus uncommitted working-tree changes
sources: backend/app/modules/store/routes/stock_transfers.py, backend/app/modules/store/services/transfer_gst.py, backend/app/modules/store/routes/in_transit.py, backend/app/modules/store/models/stock_transfer.py, frontend/src/app/dashboard/store/transfers/
---

# Store - Stock transfers, in-transit stock and GST on transfers

A stock transfer moves stock from one store to another in four steps: raise, approve, dispatch, receive. Stock is in transit between dispatch and receipt. The module overview is in [README.md](README.md). Generated references: [Store API](../../03-reference/api/store.md), [approval types](../../03-reference/approval-types.md).

## 1. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Transfers list | `/dashboard/store/transfers` | Transfers with a status filter and a scope note | `frontend/src/app/dashboard/store/transfers/page.tsx:21` |
| New Stock Transfer | `/dashboard/store/transfers/new` | Raises a transfer; the page explains "approval, dispatch, then receipt" | `frontend/src/app/dashboard/store/transfers/new/page.tsx:104` |
| Transfer detail | `/dashboard/store/transfers/[id]` | Approval panel, Dispatch, Confirm Receipt, Cancel, GST block, Stock Transfer Note | `frontend/src/app/dashboard/store/transfers/[id]/page.tsx:133` |

The Stock page counts transfers in transit by listing transfers with the status `in_transit` (`frontend/src/app/dashboard/store/stock/page.tsx:192`).

## 2. Workflow and statuses

Status values: `pending_approval`, `approved`, `in_transit`, `received`, `rejected`, `cancelled` (`backend/app/modules/store/models/stock_transfer.py:19`). Screen labels: "Pending approval", "Approved — to dispatch", "In transit", "Received", "Rejected", "Cancelled" (`backend/app/modules/store/routes/stock_transfers.py:59`).

| From | To | Who or what triggers it | Source |
|---|---|---|---|
| (new) | `pending_approval` | A user with Transfers Create saves the transfer. Nothing moves; the source availability is checked | `backend/app/modules/store/routes/stock_transfers.py:235`, `backend/app/modules/store/routes/stock_transfers.py:370` |
| `pending_approval` | `approved` | The approval engine approves it (or approves at once when the workflow is off or no stage applies) | `backend/app/modules/store/routes/stock_transfers.py:148` |
| `pending_approval` | `rejected` | The approver rejects, or returns it for changes. Serial numbers booked on it are released | `backend/app/modules/store/routes/stock_transfers.py:162` |
| `pending_approval` or `approved` | `cancelled` | The person who raised it, or a holder of Transfers Delete | `backend/app/modules/store/routes/stock_transfers.py:342`, `backend/app/modules/store/routes/stock_transfers.py:350` |
| `approved` | `in_transit` | Dispatch from the sending store. `transfer_out` is posted per line | `backend/app/modules/store/routes/stock_transfers.py:384`, `backend/app/modules/store/routes/stock_transfers.py:418` |
| `in_transit` | `received` | Receipt at the receiving store. `transfer_in` is posted per line | `backend/app/modules/store/routes/stock_transfers.py:453`, `backend/app/modules/store/routes/stock_transfers.py:482` |

```mermaid
stateDiagram-v2
    [*] --> pending_approval: raise
    pending_approval --> approved: approve
    pending_approval --> rejected: reject or return
    pending_approval --> cancelled: cancel
    approved --> cancelled: cancel
    approved --> in_transit: dispatch
    in_transit --> received: receive
```

Each step in code:

- **Raise.** The store pair must differ and the destination must be active. Each item and batch pair must appear once. The total per item is checked against free stock less reservations (409 with the real numbers). Bins and serial numbers are validated at the sending store (`backend/app/modules/store/routes/stock_transfers.py:246`, `backend/app/modules/store/routes/stock_transfers.py:257`, `backend/app/modules/store/routes/stock_transfers.py:268`, `backend/app/modules/store/routes/stock_transfers.py:131`, `backend/app/modules/store/routes/stock_transfers.py:276`).
- **Dispatch.** The pick bin must still hold the quantity. The GST document is classified and the e-way bill validated. Lines post `transfer_out` at the sending store. Stock is now in transit, on neither store's balance. Vehicle, transporter and driver are recorded (`backend/app/modules/store/routes/stock_transfers.py:397`, `backend/app/modules/store/routes/stock_transfers.py:409`, `backend/app/modules/store/routes/stock_transfers.py:414`, `backend/app/modules/store/routes/stock_transfers.py:419`).
- **Receive.** The receiving store confirms the full quantity. Bins can be set per line. `transfer_in` posts at the dispatch value. A shortage or damage is received in full and corrected with a stock adjustment at the receiving store. The code does not write stock off at receipt (`backend/app/modules/store/routes/stock_transfers.py:9`, `backend/app/modules/store/routes/stock_transfers.py:464`).
- Both postings are dated with today's date. A refusal from the ledger returns 409 "Transfer ... can't be dispatched: ..." or "... can't be received: ..." (`backend/app/modules/store/routes/stock_transfers.py:370`, `backend/app/modules/store/routes/stock_transfers.py:417`, `backend/app/modules/store/routes/stock_transfers.py:480`).

## 3. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| List and open transfers | `store` / `transfers` tab access | Owner (the user who raised it); plant of the sending store; plant of the receiving store; the receiving store's manager; holders of Receive over the stores their access covers; holders of Transfers Approve for transfers pending with the routed approver | `backend/app/modules/store/routes/stock_transfers.py:205`, `backend/app/modules/store/access.py:72`, `backend/app/modules/store/access.py:84`, `backend/app/modules/store/access.py:105` |
| Raise a transfer | `store` / `transfers` / `create` | The sending store must be in the user's store scope | `backend/app/modules/store/routes/stock_transfers.py:239`, `backend/app/modules/store/routes/stock_transfers.py:252` |
| Approve or reject | The approver of the workflow `store.stock_transfer`: the manager of the sending store, plus any holder of `store:transfers:approve` | Approver | `backend/app/modules/store/services/approvals.py:137` |
| Dispatch | Feature `store` / `transfers` / `dispatch` / `edit` | Transfer in scope, and the sending store in the user's store scope | `backend/app/modules/store/routes/stock_transfers.py:389`, `backend/app/modules/store/routes/stock_transfers.py:395` |
| Receive | Feature `store` / `transfers` / `receive` / `edit` | Transfer in scope, and the receiving store in the user's store scope | `backend/app/modules/store/routes/stock_transfers.py:458`, `backend/app/modules/store/routes/stock_transfers.py:464` |
| Cancel | Transfers tab access, and being the raiser or holding Transfers Delete | Transfer in scope | `backend/app/modules/store/routes/stock_transfers.py:345`, `backend/app/modules/store/routes/stock_transfers.py:352` |
| Open the Stock Transfer Note PDF | `store` / `transfers` tab access | Transfer in scope | `backend/app/modules/store/routes/stock_transfers.py:594` |
| Edit the Stock Transfer Note in Word | `store` / `transfers` / `edit` (view for read) | Transfer in scope | `backend/app/modules/store/routes/stock_transfers.py:573` |
| Move stock between bins of one store | Feature `store` / `transfers` / `bin_moves` / `create` | The store in the user's store scope | `backend/app/modules/store/routes/bin_stock.py:177` |
| Read stock in transit | `store` / `transfers` tab access | Transfers whose sending or receiving store is in the user's store scope | `backend/app/modules/store/routes/in_transit.py:18` |

Cancel, dispatch and receive require the transfer to be inside the user's own data scope. Being able to decide its approval opens the record to read but not to act (`backend/app/modules/store/routes/stock_transfers.py:117`). The Transfers tab actions are view, create, edit, delete, approve, reject, export and print (`backend/app/core/permission_registry.py:200`). The features are registered in `backend/app/core/features/store.py:73`.

The dispatch value is hidden from users without the `stock_values` feature. The tax invoice rate and values stay visible, because the sender enters the transfer rate (`backend/app/modules/store/routes/stock_transfers.py:111`).

## 4. Approvals

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Stock transfer | `store.stock_transfer` | Stage "Manager of the sending store": the manager of the sending store. Any holder of `store:transfers:approve` may also decide it, and becomes the approver when the store has no manager | `backend/app/modules/store/services/approvals.py:137`, `backend/app/modules/store/routes/stock_transfers.py:182` |

- Self-approval is off, and a permission is required (`backend/app/modules/store/routes/stock_transfers.py:192`).
- The approval context carries the sending manager, the receiving manager and whether the transfer is between two plants (`backend/app/modules/store/routes/stock_transfers.py:184`).
- Workflows are off by default; an off workflow approves the transfer at once (`backend/app/modules/organization/services/approval_engine.py:52`, `backend/app/modules/organization/services/approval_engine.py:789`).
- Events: `transfer_submitted` to holders of `store:transfers:approve`, `transfer_dispatched` to holders of `store:transfers.receive:edit`, `transfer_received` to holders of `store:transfers:view`. Direct messages go to the raiser on approval and receipt and to the receiving store's manager on dispatch (`backend/app/modules/store/routes/stock_transfers.py:328`, `backend/app/modules/store/routes/stock_transfers.py:432`, `backend/app/modules/store/routes/stock_transfers.py:488`). See [notification-events.md](../../03-reference/notification-events.md).

## 5. GST on transfers

At dispatch the code decides which document the transfer travels on (`backend/app/modules/store/services/transfer_gst.py:1`).

| Situation | Document | Source |
|---|---|---|
| Same plant, or neither store has a plant | Delivery challan, no tax | `backend/app/modules/store/services/transfer_gst.py:61` |
| Neither plant has a GST state | Delivery challan (treated as one registration) | `backend/app/modules/store/services/transfer_gst.py:64` |
| Plants with different GSTINs | Tax invoice at the transfer value | `backend/app/modules/store/services/transfer_gst.py:79` |
| Plants under one GSTIN | Delivery challan | `backend/app/modules/store/services/transfer_gst.py:80` |
| Plants in different states | E-way bill number required before dispatch | `backend/app/modules/store/services/transfer_gst.py:98` |

- The tax uses IGST between states, and CGST plus SGST inside a state (`backend/app/modules/store/services/transfer_gst.py:132`).
- The default transfer rate is the dispatch value per unit, otherwise the item's current average. The sender can override the rate per line. A line with no usable rate is refused (`backend/app/modules/store/services/transfer_gst.py:125`, `backend/app/modules/store/services/transfer_gst.py:130`).
- Every item on a tax invoice needs an HSN or SAC code and a GST rate in the Item Master (409) (`backend/app/modules/store/services/transfer_gst.py:121`).
- A plant with no GST state, or with no GSTIN when the transfer crosses a state border, blocks the dispatch. The texts point to Organization > Plants (`backend/app/modules/store/services/transfer_gst.py:69`, `backend/app/modules/store/services/transfer_gst.py:76`).
- The e-way bill number is the 12-digit number (`backend/app/modules/store/services/transfer_gst.py:100`).
- The GST data is stored on the transfer: document type, inter-state flag, GSTINs, taxable value, CGST, SGST, IGST, tax invoice number and the e-way bill number (`backend/app/modules/store/models/stock_transfer.py:52`, `backend/app/modules/store/models/stock_transfer.py:63`).

## 6. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| Transfer | `ST-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:36` |
| Tax invoice number | `BT<state code>/<FY>/<NNNN>`, one series per state code and financial year, at most 16 characters | `backend/app/modules/store/services/transfer_gst.py:88` |
| Stock Transfer Note | Managed Word document `store_stock_transfer_note` from approval on ("Save & Edit in Word"); PDF secondary. Revision 0 when approved, 1 in transit, 2 received, so the printed copy matches the record. It becomes a tax invoice or a delivery challan between plants (title, GST facts and, for an invoice, the HSN, rate, taxable value and tax per line) | `backend/app/modules/store/routes/stock_transfers.py:21`, `backend/app/modules/store/routes/stock_transfers.py:507`, `backend/app/modules/store/services/transfer_gst.py:142` |
| Gate Outward Register (F/STR/03) | Excel; includes transfers to another plant | `backend/app/modules/store/services/iso_registers.py:16` |

The note is available only when the transfer is `approved`, `in_transit` or `received` (409 otherwise) (`backend/app/modules/store/routes/stock_transfers.py:514`).

## 7. In-transit stock

`GET /store/in-transit-stock` lists transfer lines in the status `in_transit`: transfer, store pair, document type, tax invoice and e-way numbers, dispatch time, item, quantity and value. The value is the cost the stock left with. It is reported as stock that is still owned by the company and on neither store's balance (`backend/app/modules/store/services/transfer_gst.py:192`, `backend/app/modules/store/routes/in_transit.py:1`). Values are masked without the `stock_values` feature (`backend/app/modules/store/routes/in_transit.py:22`).

No screen calls this endpoint. The client method exists (`frontend/src/lib/mmLogisticsApi.ts:125`), and no page imports it. The Stock page shows only a count of transfers in transit (`frontend/src/app/dashboard/store/stock/page.tsx:192`).

## 8. Validations and errors

| Case | Error text (start) | Source |
|---|---|---|
| No lines | "At least one item is required" | `backend/app/modules/store/routes/stock_transfers.py:242` |
| Transfer date in the future | "Transfer date ... is in the future ..." | `backend/app/modules/store/routes/stock_transfers.py:244` |
| Same store | "Source and destination store must be different" | `backend/app/modules/store/routes/stock_transfers.py:246` |
| Inactive destination | "Store '<name>' is inactive, so it can't receive stock ..." | `backend/app/modules/store/routes/stock_transfers.py:257` |
| Duplicate item or batch line | "'<item>' is listed twice ..." | `backend/app/modules/store/routes/stock_transfers.py:268` |
| Not enough free stock (409) | "Only ... of '<item>' is available in <store> ..." | `backend/app/modules/store/routes/stock_transfers.py:140` |
| Not approved yet | "Transfer ... is <status> — only an approved transfer can be dispatched." | `backend/app/modules/store/routes/stock_transfers.py:394` |
| Not in transit | "... only a dispatched (in transit) transfer can be received." | `backend/app/modules/store/routes/stock_transfers.py:463` |
| Dispatched already | "... only a transfer that hasn't been dispatched can be cancelled." | `backend/app/modules/store/routes/stock_transfers.py:350` |
| Cancel by someone else | "Only the person who raised ..., or someone with Store › Transfers › Delete, can cancel it." | `backend/app/modules/store/routes/stock_transfers.py:352` |
| Outside data access | "This stock transfer is outside your data access ..." | `backend/app/modules/store/routes/stock_transfers.py:126` |
| Missing e-way bill | "This transfer goes from ... to ... — another state — so the goods need an e-way bill ..." | `backend/app/modules/store/services/transfer_gst.py:105` |

## 9. Links to other modules

| Module | What | Source |
|---|---|---|
| Finance | The GST helpers (state codes, tax split, company GST profile); tax invoice values | `backend/app/modules/store/services/transfer_gst.py:28` |
| Organization | Plants: GSTIN, state, addresses; the approval engine | `backend/app/modules/store/services/transfer_gst.py:29`, `backend/app/modules/store/routes/stock_transfers.py:36` |
| Valuation | Dispatch value is the cost the stock left with; receipt posts at that value | `backend/app/modules/store/routes/stock_transfers.py:375` |
| Serials and bins | Serial units are booked on the transfer and released when it is rejected or cancelled | `backend/app/modules/store/routes/stock_transfers.py:174`, `backend/app/modules/store/routes/stock_transfers.py:376` |

## 10. Not built or switched off

- No screen shows the in-transit stock list (section 7).
- The code does not write off a shortage at receipt. It is corrected with a stock adjustment (`backend/app/modules/store/routes/stock_transfers.py:12`).
- The Store API has no endpoint to edit a transfer or to re-submit a rejected or cancelled one (see the transfer routes in [api/store.md](../../03-reference/api/store.md)).

## Open questions

- The `status` column of `store_stock_transfers` has the Python default `pending_approval` and the database server default `received` (`backend/app/modules/store/models/stock_transfer.py:39`). A row inserted outside the application would default to `received`. The same pattern exists for adjustments (`backend/app/modules/store/models/stock_adjustment.py:38`). Checked the models only. The owner should confirm the server default is intended for rows that existed before approval was added.
