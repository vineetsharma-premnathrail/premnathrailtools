---
doc_id: ERP-SRS-VND-001
title: Vendor master: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Vendor master: requirements

## 1. Introduction
Scope: the shared vendor master used by Procurement and Finance. Requirements were read from `backend/app/modules/p2p/routes/vendors.py`, `accounts/routes/vendors.py`, `accounts/models/vendor.py` and related files on 2026-11-25; tests were not run. See the [glossary](../../00-overview/glossary.md).

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-VND-001 | The system shall keep one vendor record per supplier, shared by Procurement and Finance. | Must | Owner 2026-10-07 | `accounts/models/vendor.py` |
| FR-VND-002 | The system shall give each vendor a unique code `V-NNNN`; a blank code on create takes the next free number. | Must | | `routes/vendors.py` `_next_code` |
| FR-VND-003 | The system shall require the company name and keep status as Active, Inactive or Blocked. | Must | | `routes/vendors.py` `_clean` |
| FR-VND-004 | The system shall validate the GSTIN (format and check digit), fill the PAN from it when the PAN is blank, and require a GSTIN for a regular GST vendor. | Must | | `accounts/routes/vendors.py` `_clean_tax_fields` |
| FR-VND-005 | The system shall refuse a new or changed GSTIN that already belongs to another vendor. | Must | Owner 2026-11-14 | `accounts/models/vendor.py` listeners |
| FR-VND-006 | The system shall hold MSME category, Udyam number, activity, valid-from and payment days, and check them on save. | Should | | `accounts/services/msme.py` |
| FR-VND-007 | The system shall record who referred a vendor (employee, external, direct) and who created it. | Could | | `accounts/services/vendor_referral.py` |
| FR-VND-008 | The system shall list vendors sorted by code ascending, with search over name, code, GSTIN, city and contact, and a status filter. | Must | Owner (tables sort by code asc) | `routes/vendors.py` `list_vendors` |
| FR-VND-009 | The system shall let a user upload, view and delete vendor documents of the fixed types; delete only own uploads unless admin. | Should | | `routes/vendors.py` documents |
| FR-VND-010 | The system shall keep a catalog of the items a vendor supplies with price, currency, MOQ, lead time and validity, linked to the Item Master item. | Must | Owner 2026-10-14 | `routes/vendors.py` catalog |
| FR-VND-011 | The system shall import the catalog from a template, updating a line with the same item name and part code in place. | Should | | `import_catalog` |
| FR-VND-012 | The system shall export vendors and a vendor's catalog to Excel; the catalog export needs the prices switch. | Should | | `export_vendors`, `export_catalog` |
| FR-VND-013 | The system shall import new vendors from a template and report names already present (by name or GSTIN) as existing, unchanged. | Should | | `import_vendors` |
| FR-VND-014 | The system shall find probable duplicate vendors (same GSTIN, same name, similar name, same PAN) without changing data. | Should | Owner 2026-11-14 | `routes/vendor_duplicates.py` |
| FR-VND-015 | The system shall delete a vendor only when no document uses it, naming where it is used. | Must | | `accounts/services/vendor_usage.py` |
| FR-VND-016 | The system shall refuse a PO, and a Before-PO requisition, to a vendor that is not Active. | Must | | `p2p/routes/rfq.py` `_ensure_vendor_can_get_po` |
| FR-VND-017 | The system shall keep bank details visible and editable only for roles with Finance `vendors:bank_details`, and never write account numbers to the audit log. | Must | | `accounts/routes/vendors.py` |
| FR-VND-018 | The system shall audit create, update, delete, import and document changes on a vendor. | Must | | `routes/vendors.py` `_audit` |
| FR-VND-019 | The system shall list, per item, the active vendors with a rate, cheapest first, for picking RFQ vendors. | Should | | `routes/vendors.py` `vendors_for_item` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-VND-001 | One GSTIN belongs to one vendor; the same PAN may appear on several vendors (one company in several states). | Model listeners; duplicates list shows PAN pairs for a look only |
| BR-VND-002 | A vendor typed code must be unique; a code cannot be blank on edit. | `_dup_check` |
| BR-VND-003 | Procurement edits commercial and contact data; bank, credit and ledger fields stay with Finance. | Route split, `bank_details` feature |
| BR-VND-004 | Item rates used for price proposals, price history and PO release updates are keyed by (vendor, Item Master id); older catalog lines are linked in Item Rates. The catalog Import is a known deviation: it matches existing lines on normalised item name plus part code (FR-VND-011). | `info_records.py`; `routes/vendors.py` `import_catalog` |
| BR-VND-005 | Catalog price cannot be negative, lead time cannot be negative, valid-to cannot be before valid-from, currency is upper-case (default INR). | `_apply_item` |
| BR-VND-006 | A vendor already on a PO, RFQ, invoice, receipt etc. is never deleted; set it Inactive or Blocked. | `vendor_usage` |
| BR-VND-007 | Deleting a vendor needs the Delete tick and the company delete rule (own record or admin). | `ensure_can_delete` |
| BR-VND-008 | Unit prices in lists and catalog are blanked for users without the Vendors prices switch. | `mask_for` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-VND-001 | Security | Reads need the Vendors tab view or one of the lookup rights; writes need the matching action; deny by default. |
| NFR-VND-002 | Security | Uploaded files go to SharePoint (no local storage); the site id is configuration, never shown. |
| NFR-VND-003 | Audit | Field names changed are logged, never bank account values. |
| NFR-VND-004 | Usability | Lists search across five fields; empty states say what to do ("No vendors yet - use + Add Vendor or Import a list."). |
| NFR-VND-005 | Integrity | GSTIN rule holds for every save path (model level), including Excel import. |
| NFR-VND-006 | Performance | List counts of documents and catalog items use one grouped query each. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-VND-005 | A vendor holds GSTIN X | Another vendor is saved with X | Refused: "GSTIN X is already on vendor <name> (<code>) - one GSTIN belongs to one vendor. Open that vendor instead, or correct the GSTIN if it was typed wrong." |
| FR-VND-004 | A regular vendor | Saved with an empty GSTIN | Refused: "A regular GST-registered vendor needs its GSTIN. If the vendor isn't registered, set the registration type to 'unregistered'." |
| FR-VND-015 | Vendor is on a PO | User clicks Delete | Refused: "Vendor '<name>' can't be deleted - it is used in a purchase order. Set its status to Inactive or Blocked instead, so it stops showing in new RFQs and POs." |
| FR-VND-016 | Vendor status Blocked | Buyer uploads a PO for it | Refused: "Vendor <name> is blocked in the vendor master, so no purchase order can be raised to it. ..." |
| FR-VND-013 | Import file with a name already present | Import runs | Row is listed under existing, not changed |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file under `backend/app/tests/`) |
|---|---|---|---|
| FR-VND-001 to 003, 008 | Add and find vendors | Vendors list; `/p2p/vendors` | `test_p2p_settings_vendors.py`, `test_vendor_list_sort_by_code.py` |
| FR-VND-005, 014 | Duplicates | Find duplicates; `/p2p/vendor-duplicates` | `test_vendor_duplicates.py` |
| FR-VND-007 | Add vendor | Referred By | `test_vendor_created_referred.py` |
| FR-VND-015 | Delete vendor | Vendor page Delete | `test_vendor_delete.py` |
| FR-VND-010, 011, 019 | Catalog and item rates | Vendor page catalog; Item Rates | `test_p2p_item_master_link.py` |
| FR-VND-016 | PO upload | Upload PO | `test_p2p_upload_po.py` |

## Open points
- Known deviation: catalog import updates a line by normalised item name and part code, not by Item Master id (`import_catalog`, about lines 587-615), against the "never match by name" rule; imported lines also carry no `store_item_id` until linked in Item Rates.
- verify: tests above were not run.
- verify: that blank GSTIN with registration "composition" or "sez" is allowed (only "regular" is checked in the code read).

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Procurement requirements](../p2p/requirements.md) · [API reference: p2p](../../12-reference/api/p2p.md)
