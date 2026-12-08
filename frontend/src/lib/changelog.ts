// What's-new changelog shown from the "Updates" button in the navbar.
// Add a new entry at the top whenever a user-facing change ships — the
// button's badge and "last updated" date are derived from entries[0].date.

export type ChangelogEntry = {
  date: string // YYYY-MM-DD
  title: string
  items: string[]
}

export const CHANGELOG: ChangelogEntry[] = [
  {
    date: '2026-12-08',
    title: 'HR: attendance, leave and overtime now cover everyone, with or without a login',
    items: [
      'Attendance, machine punches, leave, overtime and the shift roster now belong to the employee record, so people with no portal login are fully covered. The Daily register, Employee month, Monthly summary, roster, time evaluation, leave allotment and the HR dashboard list every employee who has not exited, with a "No login" or "Login deactivated" tag.',
      'On the biometric machines, each machine\'s User ID is now the person\'s Attendance ID on that machine (set on the employee record, or press Link under Attendance › Biometric punches). It no longer has to match the Employee ID.',
      'Leave: the new "+ Leave for employee" button on the Leave page saves the leave as approved at once for someone with no portal login (the balance is reduced and the supervisor is told). For someone with a working login it goes to their approver as before.',
      'Time evaluation: "Enter overtime for employee" lets HR record approved overtime for people with no login, up to the overtime worked that day. "Raise OT for approval" now raises requests only for people with a login and lists the others so HR can enter them.',
      'Employees: HR can delete an employee record that was added by mistake (no account and no history). Anyone who has left is marked Exited instead. HR cannot mark, enter or approve their own attendance, leave or overtime.',
    ],
  },
  {
    date: '2026-12-07',
    title: 'Procurement: Tally PO number first, billing status and better tracking',
    items: [
      'Once Accounts upload the Tally PO, its number is shown first everywhere: screens, vendor mails, approvals, notifications, file names, GRN, Finance, Store, Projects and the app. The portal PO number stays beside it in small text. You can also search by the Tally PO number.',
      'Nobody approves their own Purchase Requisition any more, also after "Reset to default" of the approval workflow.',
      'The requisition tracker now shows the vendor to everyone who can open the requisition, plus Expected delivery and Received so far for each line. The old Received column is now called Accepted (received and passed quality check).',
      'All POs has a new Billed column (Not billed, Received, not billed, Part billed, Billed) and a Bill status filter. A PO\'s items now show Invoiced and To invoice quantities.',
      'The Accounts role now has the "Accounts: make the PO" tick and sees all purchase orders, so Send to Accounts always reaches Accounts.',
    ],
  },
  {
    date: '2026-11-17',
    title: 'R&D: Experiments & Tests and Prototypes removed',
    items: [
      'R&D no longer has Experiments & Tests or Prototypes (prototype BOM and "Release to Production"). Prototype / Research projects stay as they are.',
      'R&D documents now belong to a project only.',
      'A project can now be deleted as soon as its attachments are removed; nothing else blocks it.',
      'The old "BOM costs" switch is now R&D › Prototype / Research › Budget & costs in Organization › Role & Permissions. It shows or hides the project budget card; roles that had the old switch keep it.',
    ],
  },
  {
    date: '2026-11-02',
    title: 'Organization: choose what each role sees',
    items: [
      'Admins can now decide, role by role, which form sections, dropdown values and list columns people see. Open Organization › Role & Permissions and click the "Visibility" chip on a tab.',
      'First use is Procurement › Purchase Requisitions: for example, a Store Keeper can be limited to the Purpose "Store stock refill".',
      'Someone whose role does not allow a value gets a clear message naming the values they can pick and where an admin can widen it.',
      'Sections holding a required field can never be hidden; admins and Directors always see everything.',
    ],
  },
  {
    date: '2026-08-05',
    title: 'CRM Activities: photos & fixes',
    items: [
      'Add photos to an Activity (camera or drag & drop) — visible from the Organization\'s Activities tab, the Inquiry\'s Activities tab, and the Activities list view.',
      'Fixed: an Organization\'s Activities tab now shows activities logged against its Inquiries/Tenders even if the activity was logged before the Inquiry was reassigned to this Organization.',
      'Fixed: logging an Activity against an Inquiry or Tender now offers a searchable dropdown of that organization\'s records instead of typing the ID by hand.',
      'Teams app: added camera/media permission so "Take photo" works inside Teams on mobile and desktop (requires reinstalling the updated Teams app package).',
    ],
  },
  {
    date: '2026-08-05',
    title: 'Purchase: material remarks & photos',
    items: [
      'Purchase Requisition materials now have a remarks field for notes like vendor lead times.',
      'View material photos directly from the Purchase Requisition page — the same gallery uploaded from the Service Request\'s Materials tab.',
      'CRM Activities: added a date field, structured Minutes of Meeting items, and contact linking.',
    ],
  },
  {
    date: '2026-08-03',
    title: 'Feedback',
    items: [
      'New "Feedback" nav item — send issues or suggestions straight to the admin team.',
      'Admins get a feedback bell on Users & Roles showing unread feedback, with a popup to review it.',
    ],
  },
  {
    date: '2026-08-03',
    title: 'MOM PDF export & login page cleanup',
    items: [
      'CRM Inquiry "Export MOM" now offers a PDF download alongside Word (.docx).',
      'Minutes of Meeting "Responsibility" column now always shows the BD Owner, not a client contact.',
      'Cleaned up the sign-in page — removed the status badge, tagline, and duplicate logo.',
    ],
  },
  {
    date: '2026-08-02',
    title: 'Calendar fix',
    items: [
      'The date picker calendar no longer gets clipped inside scrollable panels.',
    ],
  },
  {
    date: '2026-08-02',
    title: 'CRM: Minutes of Meeting export',
    items: [
      'Export a formatted Minutes of Meeting Word document directly from an inquiry\'s Activities tab.',
      'Add/edit organizations from every CRM page, not just the Organizations list.',
      'Activities now show organization and contact context.',
    ],
  },
  {
    date: '2026-08-02',
    title: 'Service request email fix',
    items: [
      'The Premnathrail logo in service request emails now displays correctly for all email clients.',
    ],
  },
  {
    date: '2026-08-01',
    title: 'Purchase module improvements',
    items: [
      'Purchase Requisition status can now be manually overridden.',
      'Materials are automatically marked "issued" once fully received.',
    ],
  },
]
