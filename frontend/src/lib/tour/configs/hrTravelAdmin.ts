import { TourConfig } from '../types'

export const HR_TRAVEL_STATUS_OPTIONS = [
  { value: 'Pending', meaning: 'Raised and waiting for the reporting manager (or HR) to decide.' },
  { value: 'Approved', meaning: 'Trip allowed — tickets / stay / advance can be arranged.' },
  { value: 'Rejected', meaning: 'Not allowed; the reason is shown under the approver.' },
  { value: 'Cancelled', meaning: 'Withdrawn by the employee before travelling.' },
  { value: 'Completed', meaning: 'Trip is over and closed.' },
]

const config: TourConfig = {
  id: 'hr-travel-admin',
  pageTitle: 'Travel (HR)',
  steps: [
    {
      target: 'hr-travel-search',
      title: 'Search',
      purpose: 'Finds travel requests by request number, employee, city or purpose. Managers also see their own team\'s requests under Approvals.',
      why: 'Approving travel before the trip controls cost — tickets and advances are only arranged for approved trips.',
    },
    {
      target: 'hr-travel-status-filter',
      title: 'Travel status',
      options: HR_TRAVEL_STATUS_OPTIONS,
    },
    {
      target: 'hr-travel-date-from',
      title: 'From date',
      purpose: 'Filters by departure date.',
    },
    {
      target: 'hr-travel-date-to',
      title: 'To date',
      purpose: 'End of the date range. "Clear filters" resets everything.',
    },
    {
      target: 'hr-travel-table',
      title: 'Travel requests',
      purpose: 'Request number (with the number of attached files), employee, route and purpose, departure and return date and time, travel mode (with "+ stay" if a hotel is needed), estimated cost and advance asked, approver (or who decided, with remarks) and status.',
      why: '"HR (no manager)" means the employee has no reporting manager — any HR user decides. Set the manager in the employee record to route future requests properly.',
    },
    {
      target: 'hr-travel-status-badge',
      title: 'Travel status',
      options: HR_TRAVEL_STATUS_OPTIONS,
    },
    {
      target: 'hr-travel-row-actions',
      title: 'Files / Approve / Reject / Mark completed',
      purpose: '"Files" (or a click on the row) opens the request with its tickets, bookings and approval letters — view, download or add more. Approve and Reject appear only where you may decide (reject needs a reason so they can re-plan). "Mark completed" closes an approved trip once it is over.',
      after: 'The employee is notified of the decision.',
    },
  ],
}

export default config
