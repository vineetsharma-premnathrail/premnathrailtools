"""Procurement → Settings on the shared settings framework.

Who approves requisitions and POs is no longer a Procurement setting
(2026-10-08): it is the approval workflows "Purchase requisition" and
"Purchase order" in Organization › Approval Workflows (app/modules/p2p/approvals.py),
seeded from the old `pr_approvers` / `po_approvers` values, which stay in
module_settings only as the seed source and are no longer shown or edited here.
What remains: RFQ by email, the Accounts users and the PO signature. Removed
2026-12-02 (owner): "Company terms & conditions" and "PO terms pages" (the PO terms
pages now start from the standard text in p2p/po_terms.py). Removed 2026-11-14 (owner): the approval-chain preview card, the
notification rules (who is told is Organization › Roles › Notifications) and the
invoice match tolerances (moved to Finance › Settings, accounts/settings.py)."""
from app.core.settings_framework import ModuleSettingsDef, SettingSpec, register_module_settings, get_setting as _get

P2P_SETTING_GROUPS = {
    "rfq": "RFQ by email",
    "purchase_orders": "Purchase Orders (Accounts)",
    "goods_receipt": "Goods receipt",
}

_SPECS = [
    SettingSpec("rfq_quote_days", "rfq", "Days vendors get to quote", "int", 3, min=1, max=60,
                help="The default quote-by date on a new RFQ: today + this many days (the purchaser can change it per RFQ). "
                     "Shown in the RFQ email."),
    SettingSpec("rfq_min_vendors", "rfq", "Minimum vendors per RFQ", "int", 3, min=1, max=10,
                help="An RFQ emailed to fewer vendors than this needs a written reason (single / limited quotation)."),
    SettingSpec("rfq_auto_reminder", "rfq", "Remind vendors a day before the quote-by date", "bool", True,
                help="Every morning the portal re-sends the RFQ to vendors who haven't quoted and whose quote-by date is "
                     "tomorrow. When the date passes, the purchaser is told how many quotes came in."),
    # Extra quantity on a GRN (owner, 2026-12-09): a line may be received above the PO's pending quantity, with the store's
    # reason on that line, up to this % of the PO line's ordered quantity. 0 = never more than pending.
    # Owner, 2026-12-09 ("koi rule nahi abhi, sab allow"): ON = any extra quantity may be received, reason optional;
    # OFF = the % limit below applies again, with the reason required.
    SettingSpec("grn_extra_no_limit", "goods_receipt", "Receive any extra quantity on a goods receipt (no limit)", "bool", True,
                help="On: the store may receive more than the PO has pending, any amount; a reason for the extra is optional. "
                     "Off: the extra is limited to the percentage below and the reason is required."),
    SettingSpec("grn_extra_tolerance_pct", "goods_receipt", "Extra quantity allowed on a goods receipt (%)", "decimal", 10,
                min=0, max=100,
                help="When the vendor sends more than the PO still has pending, the store may receive the extra on the GRN "
                     "itself, but must write the reason on that line. Allowed up to this percentage of the PO line's ordered "
                     "quantity - e.g. 10 lets 27.5 in on a line of 25 ordered. Above it the store must talk to Purchase first. "
                     "0 = never more than the pending quantity."),
    # Accounts users moved to Role & Permissions (owner, 2026-12-03): the tick Procurement > Purchase Orders > "Accounts: make the
    # PO" decides (rfq_handoff.po_desk_users). The old "po_desk_users" setting row is no longer read.
    # The buyer of each requisition line comes only from Buyer responsibility
    # (Item Master category -> buyer, p2p/buyer_responsibility.py). "Default buyer"
    # and "Buyer for each item type" were removed on 2026-11-14; their old
    # module_settings rows are no longer read.
]

# The approving Partner's signature stamped on the Tally PO (p2p/po_signature.py, owner 2026-12-01).
from app.modules.p2p.po_signature import GROUP as _PO_SIGN_GROUP, GROUP_LABEL as _PO_SIGN_LABEL, setting_specs as _po_sign_specs  # noqa: E402

P2P_SETTING_GROUPS[_PO_SIGN_GROUP] = _PO_SIGN_LABEL
_SPECS += _po_sign_specs()

register_module_settings(ModuleSettingsDef(
    module_key="p2p", label="Procurement",
    specs={s.key: s for s in _SPECS}, groups=P2P_SETTING_GROUPS,
))


def get_setting(db, key: str):
    return _get(db, "p2p", key)
