"""Procurement features (module › tab › feature). See permission_registry.FEATURES.

`inherit` names the tab action that guarded each feature action before
features existed, so roles that were never customised keep exactly the
access they had. Record-level rules stay on top (named approvers, the PR's
Store Manager for issue-from-stock, requester-only attachment uploads, the
Purchase-team app gate, data scope, the Settings PR/PO approvers).

Prices: each tab that shows money has its own "Prices & rates" switch (a
feature belongs to one tab, and a single module-wide switch would have to
inherit from one tab's View — users of the other tabs would lose prices on
day 1). Anyone holding Edit on the RFQ / Purchase Orders / Vendors tab
always sees that tab's prices: they type them, and a blanked rate sent back
on save would wipe the real one (app/modules/p2p/pricing.py)."""
from app.core.assignee_rules import register_pickers
from app.core.permission_registry import _feature, register_features
from app.core.visibility import register_visibility
from app.modules.p2p.models.p2p_request import P2P_PURPOSES, P2P_REQUEST_PRIORITIES

_PRICES_HINT = ("Unit prices, tax, line totals and order values. Off = those figures are blanked on screen and in the API. "
                "Holders of Edit on this tab always see them (they enter the rates).")

register_features(
    "p2p", "purchase_requisitions",
    _feature("my_requisitions", "Approved / Rejected segments", "subtab", {"view": "view"},
             "The Approved and Rejected segments on the Purchase Requisitions page."),
    # Explicit tick only (owner, 2026-11-19): View on the tab alone used to open every requisition in the
    # data scope, so a requester saw colleagues' PRs, prices and files. Buyers get it via Purchase Desk.
    _feature("all_requisitions", "All segment (other people's requisitions)", "subtab", {"view": None},
             "The All segment on the Purchase Requisitions page: every requisition this person's data access allows them to see, "
             "not only their own and the ones they approve or buy. Only ticking it on a role grants it. "
             "Data access (Role & Permissions > Data access) still decides which ones those are."),
    _feature("approvals", "Waiting for me segment", "subtab", {"view": "view"},
             "The Waiting for me segment: requisitions waiting for this person's decision. Only people named as PR approvers "
             "in Organization > Approval Workflows get a list in it, whatever the role says."),
    _feature("purchase_order", "Purchase order block", "section", {"view": "view"},
             "The Purchase Order card on a requisition (vendor, PO lines, PO document) for the people who buy or approve it."),
    _feature("fulfilment", "Stock check & issue from stock", "action", {"view": "view", "create": "view", "edit": "edit"},
             "See each line's store-stock check, issue lines from stock (only the PR's Store Manager or an admin can) and send lines to procurement (Purchase team)."),
    _feature("buyer", "Assign purchaser", "action", {"edit": "edit", "view": "view"},
             "Assign or change the Purchase-team purchaser of an approved requisition, or move one line's not-yet-ordered quantity to another purchaser."),
    _feature("my_lines", "My Lines tab", "subtab", {"view": "view"},
             "The My Lines tab of Procurement (Purchase team): requisition lines this person buys — to quote, ordered, waiting for goods."),
    _feature("all_lines", "All purchasers' lines (purchase head)", "action", {"view": None, "edit": None},
             "See and work every purchaser's lines: raise RFQs, award, upload POs and short-close lines bought by someone else. "
             "Only ticking it on a role grants it."),
    _feature("attachments", "Attachments", "section", {"view": "view", "create": "view", "delete": "delete"},
             "See, upload and remove supporting files. Uploading still needs Create (own PR) or Edit; removing only your own files."),
    _feature("close", "Close / short-close", "action", {"view": "view", "edit": "edit"},
             "Close a fully received requisition, or short-close a partly received one (writes the balance off)."),
    _feature("history", "Audit history", "section", {"view": "view"},
             "The requisition's change / approval history log."),
    _feature("prices", "Prices & PO values", "sensitive", {"view": "view"},
             "PO value, PO unit prices, tax and line totals shown on a requisition. Off = blanked on screen and in the API."),
)

register_features(
    "p2p", "rfq",
    _feature("vendor_quotes", "Vendor quotations", "subtab",
             {"view": "view", "create": "edit", "edit": "edit", "delete": "delete"},
             "Vendor quotation files and line-wise quotes on an RFQ: add, change and remove them (only your own files)."),
    _feature("comparison", "Quotation comparison", "subtab", {"view": "view", "export": "export"},
             "The side-by-side quotation comparison and its Excel export."),
    _feature("award", "Award / split award", "action", {"view": "view", "edit": "edit"},
             "Select the winning vendor quotation, or award lines to several vendors."),
    _feature("send_to_accounts", "Send to Accounts for PO", "action", {"view": "view", "edit": "edit"},
             "Send the awarded vendors of an RFQ to Accounts with the vendor's files, and take awards back before that."),
    # 2026-12-10: inherits Edit on R.F.Q - the access that let a purchaser empty a draft's lines before; nobody could cancel one.
    _feature("cancel_rfq", "Discard / cancel RFQ", "action", {"view": "view", "delete": "edit", "cancel": "edit"},
             "Discard a draft RFQ (never sent), or cancel a sent one with a reason: its requisition lines are free for a new RFQ. "
             "Refused once a PO exists on it, and - except for an admin, with a reason - once awards are saved."),
    _feature("reopen", "Ask to reopen after Send to Accounts for PO", "action", {"view": "view", "create": "edit"},
             "Ask to take a vendor back from Accounts (its PO is cancelled if nothing was received or billed). "
             "Needs an Accounts user (Procurement > Settings) and the RFQ's purchaser to approve."),
    _feature("prices", "Prices & rates", "sensitive", {"view": "view"}, _PRICES_HINT),
)

register_features(
    "p2p", "mis",
    _feature("purchase_tracking", "Purchase tracking Excel", "action", {"view": "view", "export": "export"},
             "Excel of every requisition line: RFQ, vendor, rates, PO, approvals, goods receipt. "
             "Prices follow each tab's Prices switch."),
)

register_features(
    "p2p", "purchase_orders",
    _feature("amendments", "Amendments & versions", "subtab", {"view": "view", "create": "edit", "cancel": "edit"},
             "PO amendments (raise / withdraw) and the PO's version history."),
    _feature("delivery_costs", "Delivery costs", "section",
             {"view": "view", "create": "edit", "edit": "edit", "delete": "edit"},
             "Freight / packing / other delivery charges on a PO and their landed-cost vouchers."),
    _feature("service_entries", "Service entries", "section",
             {"view": "view", "create": "create", "approve": "approve", "cancel": "cancel"},
             "Confirm services received against a PO's service lines, accept or cancel service entries."),
    _feature("po_document", "PO document", "action", {"view": "view", "create": "edit"},
             "Download the PO document, and upload the Tally PO (number + PDF) on a draft PO — needed before it goes for approval."),
    _feature("link_item", "Link PO line to Item Master", "action", {"view": "view", "edit": "edit"},
             "Link an older PO line to its Item Master item so goods can be received against it."),
    _feature("history", "PO history", "section", {"view": "view"},
             "The PO's receipt / invoice / change history."),
    # Accounts (2026-11-27, was PO Desk): the GST certificate, bank proof and other files the buyer shared when sending
    # the vendor to Accounts. Explicit tick only (identity / bank papers): View on the tab alone never opens them, so a
    # Purchase Orders viewer does not see them. Off = the file names are hidden and the files can't be opened from the entry.
    _feature("documents", "Vendor papers sent to Accounts", "section", {"view": None},
             "GST certificate, bank proof and other files the purchaser sent with the RFQ when the vendor was sent to Accounts. "
             "Only ticking it on a role grants it (the Accounts role has it)."),
    _feature("prices", "Prices & rates", "sensitive", {"view": "view"}, _PRICES_HINT),
    # Who the Accounts PO work goes to (owner, 2026-12-03 - was a list in Procurement > Settings): explicit tick only, an
    # admin is not an Accounts user by being admin. Holders get Sent-to-Accounts work and notices and approve a request
    # to take a vendor back; uploading the PO still needs Create on Purchase Orders.
    _feature("accounts_desk", "Accounts: make the PO", "action", {"view": None, "edit": None},
             "This person is an Accounts user: vendors a purchaser sends to Accounts come to them (notices, the Sent to Accounts "
             "list), they upload the Tally PO and approve a request to take a vendor back. Only ticking it on a role grants it."),
)

register_features(
    "p2p", "vendors",
    _feature("documents", "Vendor documents", "subtab", {"view": "view", "create": "edit", "delete": "delete"},
             "A vendor's documents (GST, PAN, MSME, agreements …): see, upload and remove (only your own)."),
    _feature("catalog", "Vendor catalog", "subtab",
             {"view": "view", "create": "edit", "edit": "edit", "delete": "edit", "import": "import", "export": "export"},
             "The items a vendor supplies: add, change, remove, import and export catalog lines."),
    _feature("info_records", "Item Rates tab", "subtab",
             {"view": "view", "create": "edit", "edit": "edit", "delete": "delete"},
             "The Item Rates tab of Procurement: saved vendor rates per item (rate contracts, last PO and quoted rates) and the approved-vendor list."),
    _feature("prices", "Prices & rates", "sensitive", {"view": "view"}, _PRICES_HINT),
)

# "Assign to" rules per role (core/assignee_rules.py). A requisition line's buyer
# comes from Settings (Buyer responsibility, by Item Master category), not a pick, so it is not
# checked; PR / PO approvers are fixed in Settings and never take a rule.
register_pickers("p2p", "purchase_requisitions",
                 ("buyer", "Assign purchaser to", "Who this role may assign (or re-assign) as the purchaser of an approved requisition."))

# UI visibility per role (core/visibility.py): what a member of a role sees on the
# New / Edit requisition form and the requisitions list. Purpose and priority
# values are the coded ones (never retyped); a value a role does not allow is
# also refused by the server (routes/p2p_requests.py). "Purpose & Charging" and
# "Item Details" hold required fields, so they are locked (always shown).
# Money columns are not offered here: they stay behind the "Prices & PO values" switch.
register_visibility(
    "p2p", "purchase_requisitions",
    label="Purchase Requisitions — form, page & list",
    screens=(("form", "New Requisition form"), ("detail", "Requisition page"), ("list", "Requisitions list")),
    sections=(
        # New / Edit Requisition form
        ("purpose_charging", "Purpose & Charging", "Purpose and the project / R&D project it is charged to.", True, "form"),
        ("request_details", "Request Details", "Required date, priority and who to notify.", False, "form"),
        ("item_details", "Item Details", "The item lines.", True, "form"),
        ("remarks", "Remarks", "Free-text remarks on the requisition.", False, "form"),
        ("attachments", "Attachments", "Specification / reference files on the form.", False, "form"),
        # Requisition page (dashboard/p2p/[id]). Visibility is the cosmetic layer: the feature grants
        # (Purchase order block, Attachments, Audit history) still decide who may see the data at all.
        ("detail_header", "Request summary",
         "Number, purpose, status, priority, requester and what it is charged to.", True, "detail"),
        ("detail_people_dates", "People & dates", "Requested by, purchaser, request date and required-by date.", False, "detail"),
        ("detail_remarks", "Remarks", "The requester's remarks shown under the summary.", False, "detail"),
        ("detail_approval_flow", "Approval flow",
         "Who has to approve and who already did. Hiding it only removes the card; approvers still decide from My Approvals.",
         False, "detail"),
        ("detail_lines", "Item Details", "The item lines of the requisition.", True, "detail"),
        ("detail_tracker", "Progress tracker",
         "How far each line has got: RFQ, award, PO, goods received.", False, "detail"),
        ("detail_rfqs", "RFQs and vendor quotations",
         "The RFQs raised for this requisition and their quotations (the Purchase team's work area).", False, "detail"),
        ("detail_purchase_order", "Purchase order",
         "The Purchase Order card. Who may open it is still set by Role & Permissions > Purchase order block; this only hides the card on screen.",
         False, "detail"),
        ("detail_attachments", "Attachments",
         "Files attached to the requisition. Access is still set by the Attachments feature; this only hides the block on screen.",
         False, "detail"),
        ("detail_history", "History",
         "The change / approval log. Access is still set by the Audit history feature; this only hides the block on screen.",
         False, "detail"),
    ),
    options=(
        ("purpose", "Purpose", dict(P2P_PURPOSES),
         "What the purchase is for. A value not allowed here is also refused by the server.", "form"),
        ("priority", "Priority", {v: v.capitalize() for v in P2P_REQUEST_PRIORITIES}, "Standard / Urgent on the requisition form. "
         "Requisitions raised from Service Requests or work orders keep their own priority.", "form"),
    ),
    # Hiding Request Details means the form sends the default priority (Standard), so a role
    # that hides it must still allow Standard (clean_rules refuses the combination).
    section_defaults=(("request_details", "priority", "standard"),),
    tables=(
        ("requisitions", "Requisitions list", {"category": "Category", "project": "Project",
                                               "required_by": "Required By", "priority": "Priority"}, "list"),
        ("form_items", "Item lines on the form", {"make": "Make", "part_code": "Part Code", "uom": "UOM",
                                                  "in_stock": "In Stock", "ship_to": "Ship To"}, "form"),
        ("detail_lines", "Item lines on the requisition page",
         {"make": "Make", "part_code": "Part Code", "uom": "UOM", "in_stock": "Stock", "ship_to": "Ship To", "buyer": "Purchaser"}, "detail"),
    ),
)
