"""How a purchase order is named to people (owner, 2026-12-07: "Tally number everywhere").

Once Accounts have uploaded the Tally PO, the Tally PO number (PurchaseOrder.external_ref) is the
number people use: every screen, email, notification, attachment name, GRN, Finance and the app
show it first, with the portal number (po_number, PO-YYYY-NNNN) beside it in small text. Before
the upload the portal number is the only one.

API contract: wherever a response carries a purchase order's portal number under a key containing
"po_number", it also carries the Tally number under the same key with "po_number" replaced by
"tally_po_number" (po_number -> tally_po_number, latest_po_number -> latest_tally_po_number),
null when there is none. The frontend's <PoNo> / poLabel() and the app's equivalents render them.

Only purchase orders. A customer's PO number on the sales side (sales orders, service contracts,
projects' customer_po_number) is a different document and is never touched.
"""
from __future__ import annotations

from typing import Any


def tally_no(po: Any) -> str | None:
    """The Tally PO number, or None before Accounts uploaded it. Accepts a PO or None."""
    if po is None:
        return None
    ref = (getattr(po, "external_ref", None) or "").strip()
    return ref or None


def po_display(po: Any) -> str:
    """The one number to show where only one fits (Tally first, else the portal number)."""
    if po is None:
        return ""
    return tally_no(po) or (getattr(po, "po_number", None) or "")


def po_label(po: Any) -> str:
    """Text for emails, notifications, audit lines and messages: 'Tally PO 1234 (PO-2026-0015)',
    or just 'PO-2026-0015' before the Tally PO is uploaded. Use as e.g. f"PO {po_label(po)}"
    only for the portal-number case; prefer po_phrase() in sentences."""
    if po is None:
        return ""
    t, n = tally_no(po), (getattr(po, "po_number", None) or "")
    return f"{t} ({n})" if t and n else (t or n)


def po_phrase(po: Any) -> str:
    """'PO 1234 (PO-2026-0015)' / 'PO PO-2026-0015' -> for sentences: 'PO {x} was approved'."""
    if po is None:
        return "PO"
    t, n = tally_no(po), (getattr(po, "po_number", None) or "")
    if t:
        return f"Tally PO {t} ({n})" if n else f"Tally PO {t}"
    return f"PO {n}"


def label_from(po_number: str | None, tally_po_number: str | None) -> str:
    """po_label() from two plain values (rows read with a column query)."""
    t, n = (tally_po_number or "").strip(), (po_number or "").strip()
    return f"{t} ({n})" if t and n else (t or n)


def file_safe(po: Any) -> str:
    """Base for an attachment / file name: the Tally number when there is one, else the portal number."""
    return po_display(po).replace("/", "-").replace("\\", "-").strip() or "PO"
