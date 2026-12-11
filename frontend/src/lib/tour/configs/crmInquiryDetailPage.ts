import { TourConfig, TourStep } from '../types'
import quotationConfig from './crmQuotationForm'
import activityConfig from './crmActivityForm'
import momExportConfig from './crmMomExport'
import torDialogConfig from './crmTorDialog'
import { followUpListSteps } from './crmFollowUpList'

// The Inquiry detail page has six tabs (Info, Documents, Technical Offers,
// Quotations, Follow Ups, Timeline) all on one route. Each tab step below has `autoActivate:
// true`, so the tour switches tabs on the page's own behalf as it reaches
// them — otherwise a tab's content only exists once a user manually clicks
// it, and every one of its steps would silently auto-skip first.
const steps: TourStep[] = [
  {
    target: 'inquiry-tab-Info',
    title: 'Info',
    purpose: 'A read-only summary of the inquiry\'s customer organization/contact, lead info, and full product requirement — click Edit (top right) to change any of it. The Customer Organization & contact card and money values (Expected Value) show only if your role includes them.',
    autoActivate: true,
  },
  {
    target: 'inq-revision-selector',
    title: 'Revision (Current ▾)',
    purpose: 'Only appears once the product requirement has been edited at least once. Switch between "Current" and a past revision to see the requirement exactly as it was at that point, plus what changed.',
  },
  {
    target: 'inq-info-view',
    title: 'Customer Organization / Lead Info / Product Requirement',
    purpose: 'Every field entered when this inquiry was created/edited, laid out for quick reference. If a spec revision is selected (via the badge next to the Info tab), a "What changed" summary appears at the top.',
  },
  {
    target: 'inq-info-current-status',
    title: 'Current Status',
    purpose: 'A free-text running note on where things stand right now — separate from the fixed Status/Priority values below.',
    after: 'Edit it from the Edit form (top right) or the New Inquiry form — every change is recorded on the Timeline.',
  },
  {
    target: 'inq-info-status',
    title: 'Status (quick edit)',
    purpose: 'Change the inquiry\'s status directly from here without opening the full Edit form. A status that closes the inquiry (Closed - Ordered / Closed - Not Ordered) asks you to confirm first; a saved change shows a short "Status saved" note.',
    why: 'This is a quick lead-info toggle — changing it does not count as editing the requirement, so it won\'t re-arm the "Send Technical Requirement" button.',
  },
  {
    target: 'inq-info-priority',
    title: 'Customer Requirement Priority (quick edit)',
    purpose: 'Change the inquiry\'s priority directly from here without opening the full Edit form.',
  },
  {
    target: 'inq-rnd-status',
    title: 'R&D ID, revision and status',
    purpose: 'Appears once the requirement has been sent to R&D: its R&D ID (RDR-year-number), the current revision (R0, R1, …) and where R&D\'s review stands — Awaiting R&D review, Accepted, R&D asked for details (the question shows in a purple "R&D is waiting for your response" banner — answer it with Reply to R&D; the requirement itself is not sent again), Responded, Closed by R&D (R&D had nothing to share — the reason is on the request card in the Requirement Movement tab; re-send if R&D work is needed later) or Superseded (older requirements may also show Returned to BD). People with R&D access can click the R&D ID to open the requirement in R&D.',
    why: 'Each send is a new revision with its own ID, so you and R&D always talk about the same version.',
  },
  {
    target: 'crm-rnd-returned',
    title: 'Returned by R&D',
    purpose: 'Shown only when R&D sent the revision back: "Returned by R&D: <reason>". It says what you must fix — edit the inquiry or its documents, then send it again.',
    after: 'There is no Discussion channel any more; the return reason is how R&D asks for corrections.',
  },
  {
    target: 'crm-rnd-resend-btn',
    title: 'Re-send to R&D',
    purpose: 'Opens the same send dialog as "Send Technical Requirement to R&D". Your re-send becomes the next revision (R1, R2, …) and goes back to R&D for review. Never opened by the tour — you decide when to send.',
    why: 'Available as soon as R&D has returned it, even before you edit the record, because the fix may be in a document.',
  },
  {
    target: 'inq-rnd-waiting',
    title: 'R&D is waiting for your response',
    purpose: 'Shown while R&D has asked for more details on the requirement and has not got them yet: R&D\'s question, who asked and when, and how many days it has been waiting. R&D\'s due date is on hold (R&D never shows overdue) until you reply.',
    why: 'You answer on the same request, with no new revision. Rule of thumb: answer a question here; change the requirement itself only through Change requirement.',
  },
  {
    target: 'inq-rnd-waiting-reply',
    title: 'Reply to R&D',
    purpose: 'Opens the reply window: how you gave the details (Portal, Phone, Email or Meeting), your answer (at least 10 characters; for a call or meeting, a summary of what you told R&D), optional attachments, and R&D\'s new due date (today or later). R&D is told by bell, Teams and email. Shown only to roles with Send Technical Requirement (TOR) to R&D > Create; others see it greyed out. Never opened by the tour.',
    after: 'The same request stays open with the new due date and R&D\'s clock starts again.',
  },
  {
    target: 'rnd-reply-question',
    title: 'R&D\'s question',
    purpose: 'What R&D asked, read-only, so you answer exactly that.',
  },
  {
    target: 'rnd-reply-channel',
    title: 'How did you give the details',
    required: true,
    purpose: 'Portal if you type the answer here; Phone, Email or Meeting if you already told R&D that way. Then write a short summary so the record shows what was told.',
    options: [
      { value: 'Portal', meaning: 'The answer is the text below' },
      { value: 'Phone', meaning: 'You told R&D on a call; write a summary of the call' },
      { value: 'Email', meaning: 'You emailed R&D; write what you sent and when' },
      { value: 'Meeting', meaning: 'You discussed it in a meeting; write what was agreed' },
    ],
  },
  {
    target: 'rnd-reply-answer',
    title: 'Answer',
    required: true,
    purpose: 'Your answer or the summary of what you told R&D.',
    whatToEnter: 'At least 10 characters.',
    validExample: 'Axle load is 22.5 t and track gauge 1676 mm, as per the customer\'s drawing',
    invalidExample: 'Done (too short and tells R&D nothing)',
  },
  {
    target: 'rnd-reply-files',
    title: 'Attachments',
    required: false,
    purpose: 'Drawings, emails or photos that back up your answer. R&D can open them on the request.',
  },
  {
    target: 'rnd-reply-due',
    title: 'R&D due date',
    required: true,
    purpose: 'The date R&D must respond by now that you have answered. It replaces the earlier due date.',
    whatToEnter: 'Today or a later date.',
    invalidExample: 'Yesterday\'s date (rejected: the due date cannot be in the past)',
  },
  {
    target: 'rnd-reply-send',
    title: 'Send reply to R&D',
    purpose: 'Sends your answer on the same request, sets R&D\'s new due date and tells R&D.',
  },
  {
    target: 'inq-change-req-btn',
    title: 'Change requirement',
    purpose: 'Once the requirement has been sent to R&D, its Customer Requirement text (main product and every additional product) is read-only in Edit. This button opens the only way to change it: old text beside new text with the changed lines highlighted, a type of change, and for a new revision the reason, R&D due date, remarks and reference documents. Shown only to roles with Send Technical Requirement (TOR) to R&D and Edit. Never opened by the tour.',
    why: 'R&D must never find that the requirement changed under its feet: every change is a confirmed revision with a reason, or a typo fix before R&D accepted it.',
  },
  {
    target: 'change-req-mode',
    title: 'Type of change',
    purpose: 'New revision for R&D (default): the new text goes to R&D as the next revision and R&D reviews it again. Fix a typo (same revision): corrects the text inside the current revision with no new revision and no new due date; only available while R&D has not accepted the latest revision, otherwise it is greyed out.',
  },
  {
    target: 'change-req-new-text',
    title: 'New Customer Requirement',
    purpose: 'Edit the text of the product. The old text stays above it, and the changed lines are highlighted below.',
  },
  {
    target: 'change-req-reason',
    title: 'Reason',
    required: true,
    purpose: 'Why the requirement changed: Customer changed requirement, Correction of BD\'s mistake, or Other. R&D sees it with the new revision.',
  },
  {
    target: 'change-req-note',
    title: 'Note',
    purpose: 'Extra words for R&D. Required when the reason is Other (at least 10 characters).',
  },
  {
    target: 'change-req-due',
    title: 'R&D due date',
    required: true,
    purpose: 'When R&D must reply to the new revision. Today or a later date.',
  },
  {
    target: 'change-req-docs',
    title: 'Reference client documents',
    required: false,
    purpose: 'Tick client documents R&D should receive with the new revision.',
  },
  {
    target: 'change-req-save',
    title: 'Send new revision to R&D',
    purpose: 'Confirms the change: R&D gets the next revision with your reason and due date (or the typo is corrected in place). The change is recorded on the Timeline.',
  },
  {
    target: 'inquiry-tab-Technical Offers',
    title: 'Technical Offers',
    purpose: 'The offers you can quote: the ones R&D released, and the ones you upload yourself. Shown only if your role includes Inquiries & Tenders › Technical Offers (BD upload).',
    autoActivate: true,
  },
  {
    target: 'crm-bd-offer-upload-btn',
    title: 'Upload Technical Offer (BD)',
    purpose: 'Upload your own offer — a Word (.docx) or PDF file with a title and an offer date. It needs no R&D requirement, is quotable at once, and the quotation shows "Uploaded by BD, not reviewed by R&D".',
    whatToEnter: 'Title, offer date, optional notes, and the file. Only .docx or .pdf.',
    after: 'You can delete a BD offer only while no quotation uses it ("Used by quotation … — remove it from the quotation first").',
  },
  {
    target: 'crm-bd-offers-table',
    title: 'Offer list',
    purpose: 'Offer number, title, who it is from (R&D released or BD upload), date, file, and the quotations that use it. Download opens the file; Edit corrects a BD offer\'s title, date (only while no quotation uses it) or notes; Delete appears for your own uploads.',
  },
  ...quotationConfig.steps,
  {
    target: 'inquiry-tab-Documents',
    title: 'Documents',
    purpose: 'Files attached to this inquiry, split into Client Documents (received from the customer) and Internal Documents (your own working files). Shown only if your role includes Inquiries & Tenders › Documents.',
    autoActivate: true,
  },
  {
    target: 'inq-docs-client',
    title: 'Client Documents',
    purpose: 'Documents the customer sent — RFQs, drawings, specifications.',
    after: 'Pick a category, then choose a file to upload — large files (up to 100 GB) stream straight to SharePoint with progress shown; click a filename to open it (very large files open via a direct SharePoint link). Deleting is admin-only.',
  },
  {
    target: 'inq-docs-internal',
    title: 'Internal Documents',
    purpose: 'Your own working files for this inquiry — internal notes, calculations, draft quotations. Files R&D shared with BD are listed here too ("Shared by R&D"). Once the inquiry is sent to R&D, "Share with R&D" on any file gives it to R&D with one click — any time, no re-send.',
    after: 'Pick a category, then choose a file to upload — large files (up to 100 GB) stream straight to SharePoint with progress shown; click a filename to open it (very large files open via a direct SharePoint link). Deleting is admin-only.',
  },
  // Follow Ups: the tab, then the existing rows and the MOM export while the
  // add form is still closed (rows are hidden while it is open), then
  // "+ Add Follow Up" and the form's own fields.
  activityConfig.steps[0],
  ...followUpListSteps('inquiry'),
  ...momExportConfig.steps,
  ...activityConfig.steps.slice(1),
  {
    target: 'inquiry-tab-Timeline',
    title: 'Timeline',
    purpose: 'A merged, chronological history of everything that happened to this inquiry — creation, field edits, stage changes, follow-ups, quotations, and Technical Offer emails — all in one feed. Shown only if your role includes Inquiries & Tenders › Timeline.',
    autoActivate: true,
  },
  {
    target: 'inq-timeline-list',
    title: 'Timeline entries',
    purpose: 'Each entry is tagged (Created, Updated, Stage, Follow Up, Quotation, Email Sent, etc.) with who did it and when.',
  },
  {
    // Unlike "+ Add Contact"/"+ Add Inquiry" etc., this button is a real,
    // consequential send action (emails R&D), not just a toggle that reveals
    // an inline section — so the tour never clicks it, on arrival or on
    // advance. It only opens a picker dialog (the actual email only goes out
    // once the user picks documents and clicks Send inside it themselves),
    // but that distinction isn't obvious from outside, and the user should
    // always be the one who decides to open it.
    target: 'inq-tor-btn',
    title: 'Send Technical Requirement to R&D',
    purpose: 'Sends R&D the requirement — customer, its type and region, every product with its specification, and the project background (no GST, address, contact person or prices) — and puts it in the R&D team queue with a Response Due Date and your remarks. The first send creates the R&D ID and revision R0; every later send is the next revision. Shown only to roles with Send Technical Requirement (TOR) to R&D.',
    why: 'Blocked until Product and Specification are filled in — otherwise R&D would get an empty requirement. Disabled once already sent, until the requirement is edited again (or R&D returns it).',
    after: 'Click it yourself: set the due date, remarks and reference documents and send — the tour won\'t open it for you. If you open it now, press Next for a walkthrough of the dialog.',
  },
  ...torDialogConfig.steps,
  {
    target: 'inq-back-btn',
    title: '← Back',
    purpose: 'Returns to the page you came from: the Inquiries & Tenders list, or the customer organization\'s page if you opened this inquiry from there.',
  },
  {
    target: 'inq-delete-btn',
    title: 'Delete',
    purpose: 'Deletes this inquiry — only its creator or an admin can, and only while no R&D work (offer request, tasks, R&D project) or Project Management project is linked to it.',
    why: 'This cannot be undone — a confirmation dialog appears before anything is actually deleted.',
  },
  {
    target: 'inq-admin-delete-btn',
    title: 'Delete (admin)',
    purpose: 'Admins only. Deletes the inquiry although an old sales order refers to it. Asks for a reason (at least 10 characters), recorded in the audit log. An inquiry that a project or R&D work still uses is never deleted.',
  },
  {
    target: 'inq-change-lost-reason-btn',
    title: 'Change lost reason',
    purpose: 'Shown on an inquiry closed as not ordered. Corrects the recorded lost reason, competitor or remarks without changing the status.',
  },
  {
    // Kept as a plain informational step, not autoActivateOnAdvance — this
    // tour is view-only. Clicking Edit switches the Info tab into the full
    // Inquiry form, which has its own separate tour (start the tour again
    // once the form is open) rather than continuing this one, so a viewer
    // who never opens the form never sees steps for fields they can't see.
    target: 'inq-edit-btn',
    title: 'Edit',
    purpose: 'Switches the Info tab into the full Inquiry form, pre-filled with this inquiry\'s current values.',
    after: 'Click it yourself, then start the tour again for a field-by-field walkthrough of the edit form.',
  },
]

const config: TourConfig = {
  id: 'crm-inquiry-detail-page',
  pageTitle: 'Inquiry Detail',
  steps,
}

export default config
