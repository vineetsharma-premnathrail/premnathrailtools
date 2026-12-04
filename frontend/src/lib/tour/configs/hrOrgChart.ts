import { TourConfig } from '../types'

const config: TourConfig = {
  id: 'hr-org-chart',
  pageTitle: 'Org Chart',
  steps: [
    {
      target: 'hr-nav-org_chart',
      title: 'Org Chart tab',
      purpose: 'The company\'s reporting structure: who reports to whom. Every employee can see it. It shows no personal data, only names, Work IDs, designations, departments, plants and work email.',
      why: 'The chart is built from each person\'s Reporting Manager. That same field decides who approves their leave and many requests in other modules, so a wrong line sends approvals to the wrong person.',
    },
    {
      target: 'hr-org-search',
      title: 'Find a person',
      purpose: 'Highlights everyone whose name, Work ID or designation matches, opens the teams above them and moves the chart to the first match.',
      whatToEnter: 'Any part of a name, Work ID or designation.',
      validExample: 'welder or "sharma" or 1042',
      after: 'The match count shows. Press Enter (or the arrows) to step through the matches.',
    },
    {
      target: 'hr-org-filter',
      title: 'Filter',
      purpose: 'Show only one department or plant (with the managers above them), or only people with no reporting line. Also switches contract labour on or off.',
    },
    {
      target: 'hr-org-expand-all',
      title: 'Expand all',
      purpose: 'Opens every team. The chart starts with the top two levels open.',
    },
    {
      target: 'hr-org-collapse-all',
      title: 'Collapse',
      purpose: 'Folds the chart back to the top two levels.',
    },
    {
      target: 'hr-org-level',
      title: 'Expand to level',
      purpose: 'Opens the chart down to the level you pick.',
    },
    {
      target: 'hr-org-canvas',
      title: 'The chart',
      purpose: 'Scroll to zoom, drag the background to move. Click the number under a card (or double-click the card) to open or close its team. Click a card to see the person on the right.',
      after: 'The managers above the person are highlighted, their direct reports are ringed and everyone below them is tinted.',
    },
    {
      target: 'hr-org-panel',
      title: 'Profile panel',
      purpose: 'Designation, department, plant, who they report to, team size and work email. HR also sees grade, joining date and status. Close it with the X; clicking another card switches it.',
      why: 'To change who someone reports to, HR edits the Reporting Manager on the employee record; the change shows in that record\'s History.',
    },
    {
      target: 'hr-org-open-record',
      title: 'Open full record',
      purpose: 'HR only. Opens the person\'s employee record.',
    },
    {
      target: 'hr-org-export',
      title: 'Export',
      purpose: 'Saves the chart exactly as you see it (what is open, filters, highlight) as a PNG picture or an A3 PDF, with the organisation name and date on top. Each export is recorded.',
    },
  ],
}

export default config
