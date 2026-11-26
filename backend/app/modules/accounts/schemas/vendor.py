from datetime import date, datetime
from pydantic import BaseModel


class VendorCreate(BaseModel):
    code: str
    name: str
    gstin: str | None = None
    pan: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    pin_code: str | None = None
    contact_name: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    bank_name: str | None = None
    bank_account_no: str | None = None
    ifsc_code: str | None = None
    account_holder_name: str | None = None
    credit_limit: float | None = None
    payment_days: int | None = None
    early_payment_discount_pct: float | None = None
    gl_reconciliation_account_id: int | None = None
    gst_registration_type: str | None = None
    default_expense_gl_account_id: int | None = None
    website: str | None = None
    msme_category: str | None = None
    udyam_number: str | None = None
    msme_activity: str | None = None
    msme_valid_from: date | None = None
    terms_conditions: str | None = None
    referral_type: str | None = None  # employee / external / direct
    referred_by_user_id: int | None = None
    referred_by_name: str | None = None
    referred_by_phone: str | None = None
    status: str = "active"


class VendorUpdate(BaseModel):
    code: str | None = None
    name: str | None = None
    gstin: str | None = None
    pan: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    pin_code: str | None = None
    contact_name: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    bank_name: str | None = None
    bank_account_no: str | None = None
    ifsc_code: str | None = None
    account_holder_name: str | None = None
    credit_limit: float | None = None
    payment_days: int | None = None
    early_payment_discount_pct: float | None = None
    gl_reconciliation_account_id: int | None = None
    gst_registration_type: str | None = None
    default_expense_gl_account_id: int | None = None
    website: str | None = None
    msme_category: str | None = None
    udyam_number: str | None = None
    msme_activity: str | None = None
    msme_valid_from: date | None = None
    terms_conditions: str | None = None
    referral_type: str | None = None  # employee / external / direct
    referred_by_user_id: int | None = None
    referred_by_name: str | None = None
    referred_by_phone: str | None = None
    status: str | None = None


class BankChangeDecisionPayload(BaseModel):
    reason: str | None = None
    # The `pending_bank_version` the approver was shown (N1): refused when the pending change was edited after that.
    pending_version: str | None = None


class VendorResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    code: str
    name: str
    gstin: str | None = None
    pan: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    pin_code: str | None = None
    contact_name: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    bank_name: str | None = None
    bank_account_no: str | None = None
    ifsc_code: str | None = None
    account_holder_name: str | None = None
    credit_limit: float | None = None
    payment_days: int | None = None
    early_payment_discount_pct: float | None = None
    gl_reconciliation_account_id: int | None = None
    gst_registration_type: str | None = None
    default_expense_gl_account_id: int | None = None
    gl_reconciliation_account_code: str | None = None
    website: str | None = None
    msme_category: str | None = None
    udyam_number: str | None = None
    msme_activity: str | None = None
    msme_valid_from: date | None = None
    terms_conditions: str | None = None
    status: str
    created_by_id: int | None = None
    created_by_name: str | None = None
    referral_type: str | None = None
    referred_by_user_id: int | None = None
    referred_by_user_name: str | None = None
    referred_by_name: str | None = None
    referred_by_phone: str | None = None
    referred_by_label: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    # A bank-detail change waits for a second person's approval (FIN-11). The
    # account number is only ever sent masked (last 4 digits); all of it is
    # blanked for a viewer without Vendors > Bank details > View.
    bank_change_pending: bool = False
    pending_bank_name: str | None = None
    pending_bank_account_masked: str | None = None
    pending_ifsc_code: str | None = None
    pending_account_holder_name: str | None = None
    pending_bank_requested_by_id: int | None = None
    pending_bank_requested_by_name: str | None = None
    pending_bank_requested_at: datetime | None = None
    pending_bank_version: str | None = None
    bank_details_changed_at: datetime | None = None
