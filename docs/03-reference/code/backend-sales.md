# Code reference (backend): sales

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-11-28 from commit ff742397 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/sales/legacy.py`

Read-only access to HISTORIC sales orders (Sales module retired 2026-10-30).

- `get_order(db: Session, so_id: int)`: One historic order with its lines, delivery rows and billing plan loaded.
- `rows_for_machine(db: Session, erp_project_id: int)`: Open delivery rows of a historic order that sit on this machine (directly or through its RRV build).
- `live_order_for_source(db: Session, inquiry_id: int \| None, tender_id: int \| None, exclude_id: int \| None=N…`: The live historic order raised from this CRM inquiry / tender, if any (information only).
- `prices_hidden(user: User)`: True when order money must be blanked for `user`. The old Sales ›

### `app/modules/sales/models/amendment.py`

Customer changes to a confirmed order (plan §4.4 / §6.4). The proposal is a

- class `SalesOrderAmendment(Base, TimestampMixin)`: 

### `app/modules/sales/models/approval.py`

Approval history (plan §4.10) — one row per decision. `revision` is the

- class `SalesApproval(Base, TimestampMixin)`: 

### `app/modules/sales/models/attachment.py`

- class `SalesAttachment(Base, TimestampMixin, SoftDeleteMixin)`: Polymorphic attachments for orders, amendments and DP extensions.

### `app/modules/sales/models/crm_document_link.py`

- class `SalesOrderCrmDocument(Base)`: A CRM document (of the order's source inquiry / tender) linked to a sales

### `app/modules/sales/models/delivery.py`

Delivery events (SAP VL01N / PGI / POD) and the Sales-order <-> AR invoice

- class `SalesDeliveryEvent(Base, TimestampMixin)`: 
- class `SalesInvoiceLink(Base, TimestampMixin)`: 

### `app/modules/sales/models/extension.py`

Delivery-period (DP) extension (plan §4.8). Granted on the customer's

- class `SalesDeliveryExtension(Base, TimestampMixin)`: 

### `app/modules/sales/models/order.py`

Sales Order — the contract record between CRM (the pursuit) and

- class `SalesOrder(Base, TimestampMixin, SoftDeleteMixin)`: One customer contract (one PO / LOA). `so_number` is issued only at
  - `display_number(self)`
- class `SalesOrderLine(Base, TimestampMixin)`: What was sold. `qty_*` progress columns are maintained by the service.
- class `SalesOrderSchedule(Base, TimestampMixin)`: One delivery lot — for `rrv` lines one row per vehicle (qty 1), each with
- class `SalesBillingPlanLine(Base, TimestampMixin)`: One payment / billing milestone. Percentages of an SO must add up to 100.
- class `SalesOrderServiceRequest(Base)`: The service requests (SRs) a Service order bills for — one order, one or

### `app/modules/sales/models/proforma.py`

Proforma invoice (SAP VA01 type PF / F-37 down-payment request).

- class `SalesProformaInvoice(Base, TimestampMixin)`: 

### `app/modules/sales/retired_routes.py`

Catch-all for the retired Sales API (2026-10-30).

- `async sales_retired(path: str)`: 

