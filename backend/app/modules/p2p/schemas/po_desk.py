"""Request bodies of the Accounts PO work - Procurement > Purchase Orders. The queue and the handoff detail are
returned as plain dicts (built in p2p/po_desk.py) so the price switch of the tab can blank their money
fields; their shape is documented there."""
from pydantic import BaseModel


class MoveToGrnPayload(BaseModel):
    """Send an approved PO to the store. The note is optional and goes on the history."""
    note: str | None = None


class ClosePOPayload(BaseModel):
    """Close a PO (short-close): why, 5+ characters when some quantity was never received (checked in the
    route so the answer names the balance)."""
    reason: str = ""


class PapersCheckedPayload(BaseModel):
    """An Accounts user confirms the papers of a NEW vendor (GST certificate, bank proof) match the vendor master."""
    note: str | None = None
