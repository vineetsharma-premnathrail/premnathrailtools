import { TourConfig } from '../types'
import { HR_MASTERS_INTRO } from './hrMastersShared'

const config: TourConfig = {
  id: 'hr-masters-leave-types',
  pageTitle: 'HR Masters — Leave Types',
  steps: [
    ...HR_MASTERS_INTRO,
    {
      target: 'hr-mst-search',
      title: 'Search',
      purpose: 'Filters leave types by code or name as you type.',
    },
    {
      target: 'hr-mst-show-inactive',
      title: 'Show inactive',
      purpose: 'Includes leave types that are switched off (shown faded).',
    },
    {
      target: 'hr-mst-add-btn',
      title: '+ Add Leave Type',
      purpose: 'Creates a new leave type. The company normally needs only Paid Leave.',
      after: 'Opens the leave type form. The next steps walk through it.',
      autoActivateOnAdvance: true,
    },
    {
      target: 'hr-mst-lt-code',
      title: 'Code',
      required: true,
      whatToEnter: 'A short code, up to 20 characters, converted to capitals.',
      validExample: 'PL',
    },
    {
      target: 'hr-mst-lt-name',
      title: 'Name',
      required: true,
      validExample: 'Paid Leave',
    },
    {
      target: 'hr-mst-lt-quota',
      title: 'Annual quota',
      purpose: 'How many days each active employee gets per year when HR uses "Allot year" on the Leave page.',
      whatToEnter: '0 to 365, in steps of 0.5.',
      validExample: '12',
      invalidExample: '7.3 (only whole or half days)',
    },
    {
      target: 'hr-mst-lt-order',
      title: 'Order',
      purpose: 'The position of this type in drop-downs and balance cards. Lower numbers show first.',
      validExample: '1',
    },
    {
      target: 'hr-mst-lt-flags',
      title: 'Half days allowed',
      purpose: 'Employees can apply for the first or second half of a day. Untick it if this leave is taken only in full days.',
      why: 'The company uses one leave type, Paid Leave. It is always paid: the balance is checked and reduced only when the leave is approved.',
    },
    {
      target: 'hr-mst-lt-save-btn',
      title: 'Save Leave Type',
      purpose: 'Saves the leave type.',
      after: 'It applies to new leave requests straight away. Use "Allot year" on the Leave page to give everyone the quota.',
    },
    {
      target: 'hr-mst-lt-cancel-btn',
      title: 'Cancel',
      purpose: 'Closes the form without saving.',
      autoActivateOnAdvance: true,
    },
    {
      target: 'hr-mst-lt-table',
      title: 'Leave types list',
      purpose: 'Each type with its code, name, yearly quota and whether half days are allowed. A type that is not in use is shown faded.',
    },
    {
      target: 'hr-mst-lt-row-actions',
      title: 'Row actions',
      purpose: 'Edit the leave type, or Deactivate or Activate it. Leave types cannot be deleted, because past leave records refer to them.',
    },
  ],
}

export default config
