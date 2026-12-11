from datetime import date, datetime
from pydantic import BaseModel, Field


class P2PGoodsReceiptBatchPayload(BaseModel):
    """One vendor heat / batch of a batch-tracked line (Store batches)."""
    heat_number: str
    quantity: float = Field(allow_inf_nan=False)
    tc_number: str | None = None
    mfg_date: date | None = None
    expiry_date: date | None = None
    remarks: str | None = None


class P2PGoodsReceiptBatchInspectPayload(BaseModel):
    batch_id: int
    accepted_quantity: float = Field(allow_inf_nan=False)


class P2PGoodsReceiptItemPayload(BaseModel):
    po_item_id: int
    # A PO line with no item code (typed by hand on the PR): the Item Master item
    # Store gives it on this GRN — links the PO / PR line, then posts as usual.
    # Ignored on a line that already has one.
    store_item_id: int | None = None
    received_quantity: float = Field(allow_inf_nan=False)
    # Required (summing to received_quantity) for a batch-tracked item.
    batches: list[P2PGoodsReceiptBatchPayload] = Field(default_factory=list)
    # Blind receipt: the quantity the vendor's invoice / challan states —
    # received_quantity is what the store physically counted.
    invoice_quantity: float | None = Field(default=None, allow_inf_nan=False)
    # WM putaway bin (a bin of the GRN's store).
    bin_id: int | None = None
    # Serialised item: one serial number per unit received.
    serials: list[str] = Field(default_factory=list)
    vendor_warranty_until: date | None = None
    # Asked on the GRN (owner, 2026-12-03): does this line need a quality check? None = the Item Master flag
    # ("Quality check on receipt") decides, as before. True = it goes to Quality stock with an inspection lot
    # (issue only after the check); quality_inspector_id = the person who checks it (required when True).
    quality_check: bool | None = None
    quality_inspector_id: int | None = None
    # Required when this line receives more than the PO has pending (owner, 2026-12-09).
    over_receipt_reason: str | None = Field(default=None, max_length=500)


class P2PGoodsReceiptItemInspectPayload(BaseModel):
    item_id: int
    accepted_quantity: float = Field(allow_inf_nan=False)
    rejected_quantity: float = Field(default=0, allow_inf_nan=False)
    quality_status: str
    rejection_reason: str | None = None
    remarks: str | None = None
    # Batch-tracked line in several heats, partly accepted: accepted per heat.
    batches: list[P2PGoodsReceiptBatchInspectPayload] = Field(default_factory=list)
    # Serialised line, partly rejected: the serial numbers of the rejected units.
    rejected_serials: list[str] = Field(default_factory=list)


class P2PGoodsReceiptItemResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    po_item_id: int
    store_item_id: int | None = None
    item_code: str | None = None
    item_name: str
    unit: str | None = None
    ordered_quantity: float
    received_quantity: float
    accepted_quantity: float | None = None
    rejected_quantity: float | None = None
    returned_quantity: float = 0
    rejected_returned_quantity: float = 0
    quality_status: str
    # quality (in Quality stock since receipt) / lot / none (asset, no stock) / null (older GRN).
    receipt_posting: str | None = None
    # Part of received_quantity already in stock from a Before-PO receipt: settled by this GRN, not posted again.
    pre_po_qty: float = 0
    # Read-only Quality status for Store ("In quality check — lot X"): the incoming inspection lot(s) of this line,
    # filled in by the route. quality_lots = [{id, lot_number, status, decision, quantity}] (one lot per heat on batch lines).
    quality_lots: list[dict] = Field(default_factory=list)
    quality_lot_id: int | None = None  # the lead lot (an open one first); the frontend turns it into a signed ref
    quality_lot_number: str | None = None
    quality_lot_status: str | None = None
    quality_lot_decision: str | None = None
    rejection_reason: str | None = None
    remarks: str | None = None
    over_receipt_reason: str | None = None
    # Store batches of this line (heat no., TC) — filled in by the route.
    batches: list[dict] = Field(default_factory=list)
    invoice_quantity: float | None = None
    # received − invoice quantity (None when no invoice quantity was entered).
    receipt_variance: float | None = None
    bin_id: int | None = None
    bin_code: str | None = None
    serial_numbers: list[str] | None = None
    # Project unit (vehicle / lot) this line is for (from its PO line) — Store tags the stock with it — ProjectUnitChip.
    order_project_id: int | None = None
    order_project_element_id: int | None = None
    order_project_number: str | None = None
    order_project_element_no: str | None = None
    order_project_element_label: str | None = None
    order_project_display: str | None = None
    # Edit GRN: why this line's quantity / bin can't be changed by an edit (Quality lot, heats, serials, Before-PO receipt,
    # older Quality-stock path); None = they can. Invoice quantity and remarks stay editable.
    qty_locked_reason: str | None = None


class P2PGoodsReceiptCreate(BaseModel):
    purchase_order_id: int
    store_location_id: int | None = None
    received_date: date | None = None
    remarks: str | None = None
    # Gate entry + the vendor's documents (vendor invoice no. unique per vendor).
    gate_entry_number: str | None = None
    gate_entry_at: datetime | None = None
    vendor_invoice_number: str | None = None
    vendor_invoice_date: date | None = None
    delivery_challan_number: str | None = None
    delivery_challan_date: date | None = None
    eway_bill_number: str | None = None
    vehicle_number: str | None = None
    transporter_name: str | None = None
    lr_number: str | None = None
    items: list[P2PGoodsReceiptItemPayload] = Field(default_factory=list)


class P2PGoodsReceiptInspectPayload(BaseModel):
    items: list[P2PGoodsReceiptItemInspectPayload] = Field(default_factory=list)


class P2PGoodsReceiptAttachmentResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    doc_type: str
    filename: str
    content_type: str | None = None
    size: int | None = None
    created_at: datetime | None = None


class P2PGoodsReceiptResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    grn_number: str
    purchase_order_id: int
    store_location_id: int | None = None
    status: str
    received_date: date
    received_by_id: int | None = None
    remarks: str | None = None
    inspected_by_id: int | None = None
    inspected_at: datetime | None = None
    reversed_by_id: int | None = None
    reversed_at: datetime | None = None
    reversal_reason: str | None = None
    gate_entry_number: str | None = None
    gate_entry_at: datetime | None = None
    vendor_invoice_number: str | None = None
    vendor_invoice_date: date | None = None
    delivery_challan_number: str | None = None
    delivery_challan_date: date | None = None
    eway_bill_number: str | None = None
    vehicle_number: str | None = None
    transporter_name: str | None = None
    lr_number: str | None = None
    created_at: datetime | None = None
    items: list[P2PGoodsReceiptItemResponse] = Field(default_factory=list)
    # Vendor invoice / delivery challan files added at receipt (2026-11-19).
    attachments: list[P2PGoodsReceiptAttachmentResponse] = Field(default_factory=list)

    # Denormalized display fields, filled in by the route.
    po_number: str | None = None
    # The PO's number in Tally (PurchaseOrder.external_ref), shown beside the portal PO number (owner, 2026-12-07).
    tally_po_number: str | None = None
    po_date: date | None = None
    p2p_request_id: int | None = None
    p2p_number: str | None = None
    vendor_name: str | None = None
    store_location_name: str | None = None
    received_by_name: str | None = None
    inspected_by_name: str | None = None
    reversed_by_name: str | None = None
    # Populated only right after /inspect completes — items whose accepted
    # quantity could NOT be posted to the Store stock ledger (no matching
    # Item Master entry by name, or no store_location_id on this GRN), so the
    # Store team knows exactly what to add before stock reflects the receipt.
    stock_sync_notes: list[str] = Field(default_factory=list)
    # Edit GRN (2026-12-10): why the whole GRN can't be edited (reversed), and why its store can't change (a line whose stock
    # can't be moved by an edit). Per line: P2PGoodsReceiptItemResponse.qty_locked_reason.
    edit_blocked_reason: str | None = None
    store_locked_reason: str | None = None


class P2PGoodsReceiptReversePayload(BaseModel):
    reason: str


class P2PGoodsReceiptEditLine(BaseModel):
    """One line of Edit GRN (owner, 2026-12-10). Quantities are what the line should say now."""
    item_id: int
    received_quantity: float = Field(allow_inf_nan=False)
    # Asset lines only (accepted / rejected on the GRN itself, no stock): accepted + rejected = received.
    accepted_quantity: float | None = Field(default=None, allow_inf_nan=False)
    rejected_quantity: float | None = Field(default=None, allow_inf_nan=False)
    invoice_quantity: float | None = Field(default=None, allow_inf_nan=False)
    bin_id: int | None = None
    remarks: str | None = Field(default=None, max_length=2000)
    over_receipt_reason: str | None = Field(default=None, max_length=500)


class P2PGoodsReceiptEditPayload(BaseModel):
    """Edit GRN (owner, 2026-12-10): every header field and every line, with the reason for the change."""
    reason: str = Field(max_length=1000)
    store_location_id: int
    received_date: date
    remarks: str | None = None
    gate_entry_number: str | None = None
    gate_entry_at: datetime | None = None
    vendor_invoice_number: str | None = None
    vendor_invoice_date: date | None = None
    delivery_challan_number: str | None = None
    delivery_challan_date: date | None = None
    eway_bill_number: str | None = None
    vehicle_number: str | None = None
    transporter_name: str | None = None
    lr_number: str | None = None
    items: list[P2PGoodsReceiptEditLine] = Field(default_factory=list)
