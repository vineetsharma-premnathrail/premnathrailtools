// Purpose of a requisition (backend p2p/models/p2p_request.py P2P_PURPOSES): the stored code -> the words people see.
// One map for every page that shows it, so a raw code like "customer_order" never reaches the screen.
export const PURPOSE_LABELS: Record<string, string> = {
  customer_order: 'Project', machine_project: 'Service', development: 'New development',
  department: 'Department OPEX', capital: 'Asset / capital purchase', stock: 'Store requirement',
}

/** The label of a purpose code; an unknown code is shown as plain words ("some_code" -> "Some code"), never raw. */
export function purposeLabel(code: string | null | undefined): string | null {
  if (!code) return null
  return PURPOSE_LABELS[code] || code.charAt(0).toUpperCase() + code.slice(1).replace(/_/g, ' ')
}
