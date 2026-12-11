"""Undo / admin-override actions on Finance records (owner decision 2026-12-10).

Every action here keeps the books balanced: a posted effect is never edited in place — its journal is reversed
with the standard reversal (service.reverse_journal_entry: every line mirrored) and the document / register row
is put back or marked cancelled. A record that something later depends on (a later depreciation run, a later
retirement, a payment settled against an invoice, an issued GST invoice …) is refused with the reason and the
step that has to be undone first — for an admin too, because reversing out of order would leave the books and
the documents disagreeing.

The one lock an admin may override is the posting date: when the original date sits in a closed period / closed
or locked financial year, a normal user is refused and an admin (with a written reason, audited by
core.admin_override) gets the reversal dated today instead — a standard correction in the open period.
"""
from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.core.admin_override import admin_override
from app.modules.accounts.models.ar_transaction import ARTransaction
from app.modules.accounts.models.asset_accounting import AssetRetirement
from app.modules.accounts.models.bank_reconciliation import BankReconciliation
from app.modules.accounts.models.collections import AccountsCollectionNote
from app.modules.accounts.models.fixed_asset import DepreciationRunLine, FixedAsset
from app.modules.accounts.models.journal_entry import JournalEntry
from app.modules.accounts.models.party_note import PartyNote
from app.modules.accounts.models.payment_transaction import PaymentAllocation, PaymentTransaction
from app.modules.accounts.models.period_close import PeriodClose
from app.core.reporting.dates import ist_date, today_ist
from app.modules.accounts.models.vendor_invoice import VendorInvoice, VendorInvoiceLine
from app.modules.accounts.services import fiscal

MODULE = "accounts"


# ── posting-date lock (the only admin-overridable one) ───────────────────

def posting_block(db: Session, d: date) -> str | None:
    """Why nothing can be posted on `d` (closed / locked FY, closed period), or None."""
    try:
        fiscal.assert_postable(db, d)
    except ValueError as e:
        return str(e)
    pc = db.query(PeriodClose).filter(PeriodClose.accounting_period == fiscal.period_of(d)).first()
    if pc and pc.status == "closed":
        return f"Period {fiscal.period_of(d)} is closed."
    return None


def reversal_date(db: Session, user, original: date, *, override_reason: str | None, entity_type: str, entity_id: int,
                  summary: str) -> date:
    """The date to post the reversal on: the original date when its period is open; otherwise today, for an admin only."""
    block = posting_block(db, original)
    if not block:
        return original
    admin_override(db, user, reason=override_reason, entity_type=entity_type, entity_id=entity_id, module_key=MODULE,
                   action="undo_closed_period", summary=f"{summary} — reversal dated today because {original:%d-%b-%Y} is closed",
                   lock=f"{block} The undo would post its reversal on {original:%d-%b-%Y}.")
    today = date.today()
    later = posting_block(db, today)
    if later:
        raise ValueError(f"Today ({today:%d-%b-%Y}) isn't open for posting either: {later}")
    return today


def _reverse(db: Session, je_id: int | None, *, reason: str, user_id: int, on: date) -> JournalEntry | None:
    from app.modules.accounts.service import reverse_journal_entry
    if not je_id:
        return None
    je = db.get(JournalEntry, je_id)
    if je is None or je.status != "posted":
        return None  # already reversed with the document's own flow
    final = max(on, je.posting_date)
    # reverse_journal_entry() itself does not check the posting calendar, so check the date it will really use.
    # An admin's closed-period override never reaches here with a closed date: reversal_date() moves it to today,
    # and today must be open too.
    block = posting_block(db, final)
    if block:
        raise ValueError(f"The reversal of {je.entry_number} would post on {final:%d-%b-%Y}, which isn't open for posting: {block} "
                         f"Ask Finance to open that period, then try again.")
    return reverse_journal_entry(db, journal_entry_id=je_id, reason=reason, reversed_by_id=user_id, reversal_date=final)


def _release_service_billing(db: Session, invoice_id: int) -> None:
    """A cancelled sales invoice must stop showing its service request / service contract line as invoiced:
    run their own re-sync now (they also self-heal on read, but lists would show 'invoiced' until then)."""
    from app.modules.erp import billing as sr_billing
    from app.modules.erp import contracts as erp_contracts
    from app.modules.erp.models.service_contract import ServiceContract, ServiceContractBilling
    from app.modules.erp.models.service_request import ServiceRequest
    for sr in db.query(ServiceRequest).filter(ServiceRequest.ar_transaction_id == invoice_id).all():
        sr_billing.sync_invoice(db, sr)
    contract_ids = {cid for (cid,) in db.query(ServiceContractBilling.contract_id)
                    .filter(ServiceContractBilling.ar_transaction_id == invoice_id).distinct().all()}
    for c in db.query(ServiceContract).filter(ServiceContract.id.in_(contract_ids)).all() if contract_ids else []:
        erp_contracts.sync_billing(db, c)


def _need_reason(reason: str | None, what: str) -> str:
    text = (reason or "").strip()
    if not text:
        raise ValueError(f"Give the reason for {what} — it goes on the audit trail and on the reversal entry.")
    return text


# ── fixed assets ──────────────────────────────────────────────────────────

def undo_capitalisation(db: Session, *, asset_id: int, user, reason: str, override_reason: str | None = None) -> str:
    """Take a capitalised asset back out of the register: the purchase line / capital order returns to the
    Capitalisation queue and the reclassification / settlement journal (if any) is reversed. Returns the asset code."""
    reason = _need_reason(reason, "undoing the capitalisation")
    a = db.query(FixedAsset).filter(FixedAsset.id == asset_id).with_for_update().first()
    if not a:
        raise LookupError("Asset not found — reload the register.")
    if not (a.vendor_invoice_line_id or a.internal_order_id):
        raise ValueError(f"Asset '{a.asset_code}' was registered by hand, not capitalised from a bill or a capital order — "
                         f"delete it from the Asset Register instead (allowed while nothing is posted on it).")
    if a.status != "active":
        raise ValueError(f"Asset '{a.asset_code}' is {a.status} — undo the disposal / retirement first, then the capitalisation.")
    if db.query(AssetRetirement.id).filter(AssetRetirement.fixed_asset_id == a.id).first():
        raise ValueError(f"Part of asset '{a.asset_code}' has been retired — undo that retirement first.")
    if db.query(DepreciationRunLine.id).filter(DepreciationRunLine.fixed_asset_id == a.id).first() or a.depreciated_up_to:
        raise ValueError(f"Depreciation has been charged on asset '{a.asset_code}' — the asset stays in the register "
                         f"(reverse the depreciation runs newest first if the capitalisation itself was wrong).")
    code = a.asset_code
    je = db.get(JournalEntry, a.capitalisation_journal_entry_id) if a.capitalisation_journal_entry_id else None
    if je is not None and je.status == "posted":
        on = reversal_date(db, user, je.posting_date, override_reason=override_reason, entity_type="fixed_asset",
                           entity_id=a.id, summary=f"Undo capitalisation of {code}")
        _reverse(db, je.id, reason=f"Capitalisation of {code} undone: {reason}", user_id=user.id, on=on)
    a.capitalisation_journal_entry_id = None
    db.flush()
    db.delete(a)
    db.flush()
    return code


def _restore(a: FixedAsset, snap: dict) -> None:
    a.cost = snap["cost"]
    a.accumulated_depreciation = snap["accumulated_depreciation"]
    a.residual_value = snap["residual_value"]
    a.quantity = snap["quantity"]
    a.depreciated_up_to = date.fromisoformat(snap["depreciated_up_to"]) if snap.get("depreciated_up_to") else None
    a.status = snap.get("status") or "active"


def undo_retirement(db: Session, *, retirement_id: int, user, reason: str, override_reason: str | None = None) -> AssetRetirement:
    """Reverse a posted retirement (scrap / sale): its journal is reversed, a draft sale invoice is cancelled and
    the asset gets back the values it had just before."""
    from app.modules.accounts.service import cancel_ar_transaction, lock_row
    reason = _need_reason(reason, "undoing the retirement")
    ret = lock_row(db, AssetRetirement, retirement_id)
    if not ret:
        raise LookupError("Retirement not found — reload the Retirements list.")
    if ret.status != "posted":
        raise ValueError("This retirement has already been undone.")
    a = lock_row(db, FixedAsset, ret.fixed_asset_id)
    if not ret.undo_snapshot:
        raise ValueError("This retirement was recorded before undo was available (10-Dec-2026), so the asset's values before it "
                         "were not kept and it can't be put back exactly. Correct it with a journal and re-register the asset.")
    later = db.query(AssetRetirement).filter(AssetRetirement.fixed_asset_id == a.id, AssetRetirement.status == "posted",
                                             AssetRetirement.id > ret.id).first()
    if later:
        raise ValueError(f"A later retirement of '{a.asset_code}' (dated {later.retirement_date:%d-%b-%Y}) depends on this one — undo that first.")
    if a.depreciated_up_to != ret.retirement_date:
        raise ValueError(f"Depreciation on '{a.asset_code}' has been charged after this retirement (up to "
                         f"{a.depreciated_up_to:%d-%b-%Y}) — reverse those depreciation runs first, newest first.")
    inv = db.get(ARTransaction, ret.ar_transaction_id) if ret.ar_transaction_id else None
    if inv is not None and inv.status == "posted":
        raise ValueError(f"The sale invoice {inv.invoice_number} has been issued — GST law doesn't allow deleting an issued tax "
                         f"invoice. Raise a credit note against it (Finance › Sales › Credit Notes); the asset sale stays as booked.")
    on = reversal_date(db, user, ret.retirement_date, override_reason=override_reason, entity_type="asset_retirement",
                       entity_id=ret.id, summary=f"Undo retirement of {a.asset_code}")
    if inv is not None and inv.status == "pending":
        cancel_ar_transaction(db, ar_transaction_id=inv.id, reason=f"Asset retirement undone: {reason}", user_id=user.id)
    _reverse(db, ret.journal_entry_id, reason=f"Retirement of {a.asset_code} undone: {reason}", user_id=user.id, on=on)
    _restore(a, ret.undo_snapshot)
    if a.disposal_journal_entry_id and a.disposal_journal_entry_id == ret.journal_entry_id:
        a.disposal_date = a.disposal_proceeds = a.disposal_journal_entry_id = None
    ret.status = "reversed"
    ret.reason = f"{ret.reason or ''} [Undone: {reason}]".strip()
    db.flush()
    return ret


def undo_disposal(db: Session, *, asset_id: int, user, reason: str, override_reason: str | None = None) -> FixedAsset:
    """Reverse an asset disposal (Dispose on the register): reverse its journal, the asset is active again."""
    from app.modules.accounts.service import lock_row
    reason = _need_reason(reason, "undoing the disposal")
    a = lock_row(db, FixedAsset, asset_id)
    if not a:
        raise LookupError("Asset not found — reload the register.")
    if a.status != "disposed" or not a.disposal_journal_entry_id:
        raise ValueError(f"Asset '{a.asset_code}' isn't disposed.")
    ret = db.query(AssetRetirement).filter(AssetRetirement.journal_entry_id == a.disposal_journal_entry_id).first()
    if ret is not None:
        raise ValueError(f"Asset '{a.asset_code}' was retired through Retirements — undo it there (Assets › Retirements).")
    if not a.disposal_snapshot:
        raise ValueError("This disposal was recorded before undo was available (10-Dec-2026), so the asset's values before it "
                         "were not kept. Correct it with a journal and re-register the asset.")
    je = db.get(JournalEntry, a.disposal_journal_entry_id)
    on = reversal_date(db, user, je.posting_date if je else a.disposal_date, override_reason=override_reason,
                       entity_type="fixed_asset", entity_id=a.id, summary=f"Undo disposal of {a.asset_code}")
    _reverse(db, a.disposal_journal_entry_id, reason=f"Disposal of {a.asset_code} undone: {reason}", user_id=user.id, on=on)
    _restore(a, a.disposal_snapshot)
    a.disposal_date = a.disposal_proceeds = a.disposal_journal_entry_id = None
    a.disposal_snapshot = None
    db.flush()
    return a


# ── bank reconciliation ──────────────────────────────────────────────────

def _later_recon(db: Session, recon: BankReconciliation) -> BankReconciliation | None:
    return db.query(BankReconciliation).filter(
        BankReconciliation.bank_account_id == recon.bank_account_id, BankReconciliation.id != recon.id,
        BankReconciliation.status != "cancelled", BankReconciliation.statement_date >= recon.statement_date).first()


def reopen_reconciliation(db: Session, *, recon_id: int, reason: str) -> BankReconciliation:
    from app.modules.accounts.service import lock_row
    _need_reason(reason, "reopening the reconciliation")
    recon = lock_row(db, BankReconciliation, recon_id)
    if not recon:
        raise LookupError("Bank reconciliation not found — refresh the list.")
    if recon.status != "completed":
        raise ValueError(f"Only a completed reconciliation can be reopened — this one is {recon.status.replace('_', ' ')}.")
    later = _later_recon(db, recon)
    if later:
        raise ValueError(f"A later reconciliation (statement {later.statement_date:%d-%b-%Y}, {later.status.replace('_', ' ')}) is built "
                         f"on this one — cancel or reopen that one first, latest first.")
    recon.status = "in_progress"
    recon.completed_by_id = None
    recon.completed_at = None
    db.flush()
    return recon


def cancel_reconciliation(db: Session, *, recon_id: int, reason: str) -> int:
    """Cancel a reconciliation: every voucher it ticked as cleared goes back to 'pending'. Returns how many."""
    from app.modules.accounts.models.bank_statement import BankStatement
    from app.modules.accounts.service import lock_row
    _need_reason(reason, "cancelling the reconciliation")
    recon = lock_row(db, BankReconciliation, recon_id)
    if not recon:
        raise LookupError("Bank reconciliation not found — refresh the list.")
    if recon.status == "cancelled":
        raise ValueError("This reconciliation is already cancelled.")
    later = _later_recon(db, recon)
    if later:
        raise ValueError(f"A later reconciliation (statement {later.statement_date:%d-%b-%Y}) is built on this one — cancel that one first.")
    if db.query(BankStatement.id).filter(BankStatement.bank_reconciliation_id == recon.id).first():
        raise ValueError("A bank statement file is imported on this reconciliation — remove the import first (Statement Lines › "
                         "Remove import), then cancel. Vouchers booked from statement lines stay posted.")
    n = 0
    for p in db.query(PaymentTransaction).filter(PaymentTransaction.bank_reconciliation_id == recon.id).all():
        p.reconciliation_status, p.bank_reconciliation_id, p.cleared_date = "pending", None, None
        n += 1
    for p in db.query(PaymentTransaction).filter(PaymentTransaction.counter_bank_reconciliation_id == recon.id).all():
        p.counter_reconciliation_status, p.counter_bank_reconciliation_id, p.counter_cleared_date = "pending", None, None
        n += 1
    recon.status = "cancelled"
    db.flush()
    return n


# ── collection notes ─────────────────────────────────────────────────────

NOTE_EDITABLE = ("contact_person", "remarks", "follow_up_date", "promised_date", "promised_amount")


def _note_lock(note: AccountsCollectionNote, user) -> str | None:
    if note.note_type == "reminder_sent" or note.dunning_letter_id:
        return "A reminder-letter log line is written by the dunning run — cancel the letter instead."
    # 'Same day' = the Indian calendar day on both sides (created_at is stored in UTC).
    created = ist_date(note.created_at) if note.created_at else note.note_date
    if note.created_by_id != user.id:
        return "Only the person who wrote a collection note can change or delete it (on the day they wrote it)."
    if created != today_ist():
        return f"A collection note can be changed or deleted only on the day it was written ({created:%d-%b-%Y}) — add a new note instead."
    return None


def edit_collection_note(db: Session, note: AccountsCollectionNote, user, data: dict, override_reason: str | None = None) -> None:
    lock = _note_lock(note, user)
    if lock and lock.startswith("A reminder"):
        raise ValueError(lock)
    if lock:
        admin_override(db, user, reason=override_reason, lock=lock, entity_type="collection_note", entity_id=note.id,
                       module_key=MODULE, action="edit", summary="Collection note edited",
                       old_value={k: str(getattr(note, k)) for k in data})
    for k in data:
        if k not in NOTE_EDITABLE:
            raise ValueError(f"'{k}' can't be changed on a collection note.")
    if "remarks" in data and not (data["remarks"] or "").strip():
        raise ValueError("Write what was discussed — the remarks can't be empty.")
    if ("promised_date" in data or "promised_amount" in data):
        if note.note_type != "promise_to_pay":
            raise ValueError("A promised date / amount belongs only on a 'Promise to pay' note.")
        if note.promise_status != "open" or (note.promise_received or 0) > 0:
            raise ValueError("Money has already come in against this promise (or it is closed) — the promise can't be changed.")
        if "promised_amount" in data and not (data["promised_amount"] and float(data["promised_amount"]) > 0):
            raise ValueError("Enter the amount promised (more than zero).")
        if "promised_date" in data and (not data["promised_date"] or data["promised_date"] < note.note_date):
            raise ValueError("The promised date can't be empty or before the date of the promise.")
    if data.get("follow_up_date") and data["follow_up_date"] < note.note_date:
        raise ValueError("The follow-up date can't be before the contact date.")
    for k, v in data.items():
        if k == "remarks":
            v = v.strip()
        elif k == "contact_person":
            v = (v or "").strip() or None
        elif k == "promised_amount":
            v = round(float(v), 2)
        setattr(note, k, v)
    db.flush()


def delete_collection_note(db: Session, note: AccountsCollectionNote, user, override_reason: str | None = None) -> None:
    lock = _note_lock(note, user)
    if lock and lock.startswith("A reminder"):
        raise ValueError(lock)
    if lock:
        admin_override(db, user, reason=override_reason, lock=lock, entity_type="collection_note", entity_id=note.id,
                       module_key=MODULE, action="delete", summary=f"Collection note of {note.note_date:%d-%b-%Y} deleted",
                       old_value={"note_type": note.note_type, "remarks": note.remarks})
    db.delete(note)
    db.flush()


# ── admin cancel of posted documents (reverse + mark cancelled) ─────────

def _allocations_on(db: Session, target_type: str, target_id: int) -> list[PaymentAllocation]:
    return db.query(PaymentAllocation).filter(PaymentAllocation.target_type == target_type,
                                              PaymentAllocation.target_id == target_id).all()


def _live_notes(db: Session, **flt) -> list[PartyNote]:
    q = db.query(PartyNote).filter(PartyNote.status.in_(("pending", "posted")))
    for k, v in flt.items():
        q = q.filter(getattr(PartyNote, k) == v)
    return q.all()


def admin_cancel_vendor_invoice(db: Session, *, invoice_id: int, user, reason: str | None) -> VendorInvoice:
    from app.modules.accounts.service import lock_row
    inv = lock_row(db, VendorInvoice, invoice_id)
    if not inv:
        raise LookupError("Purchase invoice not found — reload the list.")
    if inv.status != "posted":
        raise ValueError(f"Invoice {inv.invoice_number} is {inv.status} — only a posted invoice needs the admin cancel "
                         f"(a pending one is cancelled with the normal Cancel).")
    lock = (f"Posted purchase invoice {inv.invoice_number} is part of the books — a normal user corrects it with a debit note "
            f"(Finance › Purchase › Debit Notes).")
    text = admin_override(db, user, reason=reason, lock=lock, entity_type="vendor_invoice", entity_id=inv.id, module_key=MODULE,
                          action="delete", summary=f"Posted purchase invoice {inv.invoice_number} cancelled with reversal",
                          old_value={"status": inv.status, "amount_due": float(inv.amount_due or 0)})
    if _allocations_on(db, "vendor_invoice", inv.id):
        raise ValueError(f"Payments / advances / debit notes are settled against {inv.invoice_number} — remove those settlements "
                         f"first (Finance › Payments, the voucher's settlements), then cancel the bill.")
    notes = _live_notes(db, vendor_invoice_id=inv.id)
    if notes:
        raise ValueError(f"Debit note {notes[0].note_number} is raised against {inv.invoice_number} — cancel it first.")
    line_ids = [i for (i,) in db.query(VendorInvoiceLine.id).filter(VendorInvoiceLine.vendor_invoice_id == inv.id).all()]
    if line_ids and db.query(FixedAsset.id).filter(FixedAsset.vendor_invoice_line_id.in_(line_ids)).first():
        raise ValueError(f"An asset was capitalised from {inv.invoice_number} — undo that capitalisation first (Assets › Capitalisation).")
    from app.modules.accounts.models.payment_proposal import PaymentProposal, PaymentProposalLine
    if db.query(PaymentProposalLine.id).join(PaymentProposal, PaymentProposal.id == PaymentProposalLine.proposal_id).filter(
            PaymentProposalLine.vendor_invoice_id == inv.id, PaymentProposal.status.in_(("draft", "submitted", "approved"))).first():
        raise ValueError(f"{inv.invoice_number} is on a payment run — take it off the run first (Finance › Payments › Payment Runs).")
    on = (date.today() if posting_block(db, inv.invoice_date) else inv.invoice_date)
    if posting_block(db, on):
        raise ValueError(f"Nothing can be posted today: {posting_block(db, on)}")
    _reverse(db, inv.journal_entry_id, reason=f"Admin cancel of {inv.invoice_number}: {text}", user_id=user.id, on=on)
    inv.status = "cancelled"
    inv.cancelled_reason = f"Admin cancel (reversed): {text}"
    inv.amount_due = 0
    db.flush()
    return inv


def admin_cancel_sales_invoice(db: Session, *, invoice_id: int, user, reason: str | None) -> ARTransaction:
    from app.modules.accounts.service import lock_row
    from app.modules.accounts.services.billing import on_ar_changed
    inv = lock_row(db, ARTransaction, invoice_id)
    if not inv:
        raise LookupError("Sales invoice not found — reload the list.")
    if inv.status != "posted":
        raise ValueError(f"Invoice {inv.invoice_number} is {inv.status} — only a posted invoice needs the admin cancel.")
    if inv.irn:
        raise ValueError(f"Sales invoice {inv.invoice_number} has an e-invoice IRN — GST law allows cancelling an IRN only on the "
                         f"e-invoice portal within 24 hours, and never deleting an issued tax invoice. Not even an admin can "
                         f"cancel it here: raise a credit note (Finance › Sales › Credit Notes).")
    lock = (f"Posted sales invoice {inv.invoice_number} is an issued tax invoice — a normal user corrects it with a credit note "
            f"(Finance › Sales › Credit Notes).")
    text = admin_override(db, user, reason=reason, lock=lock, entity_type="ar_transaction", entity_id=inv.id, module_key=MODULE,
                          action="delete", summary=f"Posted sales invoice {inv.invoice_number} cancelled with reversal",
                          old_value={"status": inv.status, "total_amount": float(inv.total_amount or 0)})
    if _allocations_on(db, "ar_transaction", inv.id):
        raise ValueError(f"Receipts / advances / credit notes are settled against {inv.invoice_number} — remove those settlements "
                         f"first, then cancel the invoice.")
    notes = _live_notes(db, ar_transaction_id=inv.id)
    if notes:
        raise ValueError(f"Credit note {notes[0].note_number} is raised against {inv.invoice_number} — cancel it first.")
    from app.modules.accounts.models.collections import AccountsDispute
    if db.query(AccountsDispute.id).filter(AccountsDispute.ar_transaction_id == inv.id,
                                          AccountsDispute.status.in_(("open", "under_review"))).first():
        raise ValueError(f"A dispute is open on {inv.invoice_number} — resolve it first (Finance › Outstanding › Disputes).")
    if db.query(AssetRetirement.id).filter(AssetRetirement.ar_transaction_id == inv.id, AssetRetirement.status == "posted").first():
        raise ValueError(f"{inv.invoice_number} is the sale invoice of an asset retirement — that sale stays as booked.")
    on = (date.today() if posting_block(db, inv.invoice_date) else inv.invoice_date)
    if posting_block(db, on):
        raise ValueError(f"Nothing can be posted today: {posting_block(db, on)}")
    _reverse(db, inv.journal_entry_id, reason=f"Admin cancel of {inv.invoice_number}: {text}", user_id=user.id, on=on)
    inv.status = "cancelled"
    inv.cancelled_reason = f"Admin cancel (reversed): {text}"
    inv.amount_due = 0
    db.flush()
    on_ar_changed(db, inv.id)            # SO billed amounts / milestones re-derived (cancelled invoices are ignored)
    _release_service_billing(db, inv.id)  # service request / service contract line back to "to bill"
    return inv


def admin_cancel_party_note(db: Session, *, note_id: int, user, reason: str | None) -> PartyNote:
    from app.modules.accounts.service import lock_row
    from app.modules.accounts.services.vouchers import remove_allocation
    note = lock_row(db, PartyNote, note_id)
    if not note:
        raise LookupError("Note not found — reload the list.")
    if note.status != "posted":
        raise ValueError(f"Note {note.note_number} is {note.status} — only a posted note needs the admin cancel.")
    kind = "debit note" if note.note_type == "debit_note" else "credit note"
    lock = f"Posted {kind} {note.note_number} is part of the books — a normal user undoes it with a fresh opposite document."
    text = admin_override(db, user, reason=reason, lock=lock, entity_type="party_note", entity_id=note.id, module_key=MODULE,
                          action="delete", summary=f"Posted {kind} {note.note_number} cancelled with reversal",
                          old_value={"status": note.status, "total_amount": float(note.total_amount or 0)})
    from app.modules.accounts.models.collections import AccountsDispute
    if db.query(AccountsDispute.id).filter(AccountsDispute.party_note_id == note.id).first():
        raise ValueError(f"{note.note_number} settled a customer dispute — that resolution stays; correct with a fresh document.")
    allocs = db.query(PaymentAllocation).filter(PaymentAllocation.source_type == "party_note",
                                                PaymentAllocation.source_id == note.id).all()
    targets = {(a.target_type, a.target_id) for a in allocs}
    on = (date.today() if posting_block(db, note.note_date) else note.note_date)
    if posting_block(db, on):
        raise ValueError(f"Nothing can be posted today: {posting_block(db, on)}")
    for a in allocs:
        remove_allocation(db, allocation_id=a.id, user_id=user.id)
    _reverse(db, note.journal_entry_id, reason=f"Admin cancel of {note.note_number}: {text}", user_id=user.id, on=on)
    note.status = "cancelled"
    note.unadjusted_amount = 0
    note.narration = f"{note.narration or ''} [Admin cancel (reversed): {text}]".strip()
    db.flush()
    if any(t == "ar_transaction" for t, _ in targets):
        from app.modules.accounts.services.billing import on_ar_changed
        for t, tid in targets:
            if t == "ar_transaction":
                on_ar_changed(db, tid)
    return note


__all__ = [
    "posting_block", "reversal_date", "undo_capitalisation", "undo_retirement", "undo_disposal", "reopen_reconciliation",
    "cancel_reconciliation", "edit_collection_note", "delete_collection_note", "admin_cancel_vendor_invoice",
    "admin_cancel_sales_invoice", "admin_cancel_party_note",
]
