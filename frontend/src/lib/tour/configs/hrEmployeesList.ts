import { TourConfig } from '../types'

const config: TourConfig = {
  id: 'hr-employees-list',
  pageTitle: 'Employees',
  steps: [
    {
      target: 'hr-nav-employees',
      title: 'Employees tab',
      purpose: 'The employee master — every employee added in HR (office, workshop, housekeeping, pantry and contract staff) with their Employee ID, department, plant, manager, joining date and status.',
      why: 'In an ERP the employee record is the single source every other HR process reads from: leave balances, attendance shifts, approvals routing (via reporting manager) and asset issue all depend on it being correct.',
    },
    {
      target: 'hr-emp-import-btn',
      title: 'Import from Excel',
      purpose: 'Adds many employees at once. Download the template, fill one row per person, then Check file: every row is checked like the Add Employee form and problems are listed with the column and the fix.',
      after: 'Import creates only the rows marked Ready; rows with problems are skipped and shown so you can correct and upload them again.',
    },
    {
      target: 'hr-emp-orgchart-btn',
      title: 'View Org Chart',
      purpose: 'Opens the reporting tree built from each employee\'s Reporting Manager field.',
      why: 'A quick way to spot people with the wrong manager — wrong managers mean leave and expense approvals go to the wrong person.',
    },
    {
      target: 'hr-emp-stats',
      title: 'Headcount cards',
      purpose: 'Active people = every active portal account. With HR profile = people whose HR record has been created. Profile missing = people who can log in but have no HR record yet.',
      after: 'Click a card to filter the list: "Profile missing" lists exactly the people HR still needs to set up.',
      why: 'Someone without an HR profile has no department, shift, manager or leave policy, so their leave/attendance cannot be processed properly.',
    },
    {
      target: 'hr-emp-search',
      title: 'Search',
      purpose: 'Finds people by name, email or employee code.',
      whatToEnter: 'Any part of the name, email or code. The list refreshes a moment after you stop typing.',
      validExample: 'PRT-0042 or "sharma"',
    },
    {
      target: 'hr-emp-filter',
      title: 'Filter',
      purpose: 'All list filters in one place: Department, Plant, Employment status, Employment type, Worker category and Portal account. The number on the button shows how many filters are on.',
      options: [
        { value: 'Department', meaning: 'Each department name once; it matches that department in every plant. Pick a Plant first to see only the departments of that plant.' },
        { value: 'Plant', meaning: 'Employees posted at one plant.' },
        { value: 'Employment status', meaning: 'Onboarding, Probation, Active, On Notice or Exited.' },
        { value: 'Employment type', meaning: 'Permanent, Contract, Trainee, Intern, etc.' },
        { value: 'Worker category', meaning: 'Office staff, factory / workshop and the other worker categories.' },
        { value: 'Portal account', meaning: 'Active accounts (default), deactivated accounts or all.' },
      ],
      after: 'Clear filters inside the panel resets them all; Done closes it.',
    },
    {
      target: 'hr-emp-table',
      title: 'Employee list',
      purpose: 'One row per person. Click a column heading (Employee, Code, Department, Designation, Plant, Joined, Status) to sort by it; click again to reverse the order. Click a row to open that employee\'s record.',
      after: 'Opens the employee page with Profile, Documents, Leave, Attendance, Assets and Lifecycle tabs.',
    },
    {
      target: 'hr-emp-status-badge',
      title: 'Status badge',
      purpose: 'The person\'s current employment status (Onboarding, Probation, Active, On Notice, Exited). "No HR profile" (orange) means HR has not created their record yet. "Account deactivated" underneath means they can no longer log in.',
      why: 'Status is not typed in by hand — it moves automatically when lifecycle events are completed (Joining → Probation, Confirmation → Active, Exit → Exited), so the history always explains the current status.',
    },
    {
      target: 'hr-emp-row-action',
      title: 'Create profile',
      purpose: 'Click a row to open the employee record. "Create profile" appears for people without an HR record and opens the profile form directly.',
    },
    {
      target: 'hr-emp-pagination',
      title: 'Pages',
      purpose: 'The list shows 50 people per page. Use Prev / Next to move between pages.',
    },
  ],
}

export default config
