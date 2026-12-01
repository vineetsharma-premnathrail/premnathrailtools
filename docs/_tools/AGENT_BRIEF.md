# Documentation writer brief (read this first)

This brief is the working agreement for every person or agent who writes Premnathrail Portal documentation. It sits next to the generators in `docs/_tools`.

## 1. Product context
Premnathrail Portal is the ERP of Premnath Rail Tools. Stack: Next.js 16 (React 19, TypeScript) in `frontend/`; FastAPI, SQLAlchemy and Alembic in `backend/`; PostgreSQL; Azure AD single sign-on; Microsoft Graph, Teams and SharePoint; an Android app in `mobile/`. Modular monolith. The core business flow every module is judged against:
**Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance.**
Users: about 200 employees plus a few external parties. Internet-facing production.

## 2. Standards you must follow
1. Read `docs/DOCUMENT_CONTROL.md` (identity, header, review cycle, quality checklist) and the matching template in `docs/_templates/`.
2. **Verified facts only.** Read the code (models, routes, services, frontend pages, tests) and the existing document, then write. Mark anything you could not verify as `verify:` and list it under "Open points". Never invent a screen, field, rule or number.
3. **Do not copy numbers that the generator already produces.** Link to `docs/12-reference/` instead (API: `api/<area>.md`, tables: `database/<area>.md`, `permissions.md`, `approval-types.md`, `notification-events.md`, `scheduled-jobs.md`, `configuration.md`, `code/backend-<area>.md`, `code/frontend.md`, `testing-inventory.md`). Use relative links.
4. **Safe to share:** no passwords, tokens, connection strings, IP addresses, internal server names or secret values. Environment variables by name only. No attack steps or exploit detail.
5. **User-visible wording:** no SAP names, transaction codes or "info record" in manuals, UI text or help. Use plain business words (PO, item rates, approved vendors, price history).
6. English, professional tone, short sentences, active voice. Field, button and screen names exactly as in the application. Dates `YYYY-MM-DD`. Tables for facts, numbered lists for procedures, Mermaid for diagrams (always with a caption and a table equivalent).
7. Every document starts with the YAML header from `DOCUMENT_CONTROL.md` (set `status: Draft`, `last_verified` to today's date from the task prompt, `version: 1.0` for new documents, increase the minor number when you revise one) and ends with **Open points** and **Related documents**.
8. Where the existing document is accurate, keep and improve it. Where it is stale, rewrite it in place (same filename). Do not delete files. If a file is a duplicate or obsolete, set `status: Deprecated`, name the replacement in the first lines, and report it in your summary.
9. Owner decisions are recorded in `CLAUDE.md` (repository root) and in the memory index `C:\Users\itsvi\.claude\projects\D--Desktop-PremnathrailPortal-Ideal\memory\MEMORY.md` with one file per decision in the same folder. Use them for context, but treat them as point-in-time notes: confirm in the code before you state them as fact, and say "by owner decision on <date>" when it is a decision. Examples to respect: the matrix permission tick alone decides authority; approval workflows start switched off; Partners are the top approvers; page links use signed record references; generated business documents are managed Word documents (PDF secondary); R&D calculator pages are not to be changed.
10. Scope of your writing: only files inside your assigned paths under `docs/`. Do not edit code, tour configs, `docs/agent-runs/`, `docs/12-reference/` (generated), `docs/_tools/`, `docs/DOCUMENT_CONTROL.md`, or `INDEX.md`. Other sessions have uncommitted work in the repository; never touch it.
11. Do not run servers, tests that need servers, migrations, or anything that changes data. Reading code is enough.

## 3. Module map (document folder, code, reference files)
| Doc folder `docs/02-modules/` | Code area (backend `app/modules/…`, frontend `src/app/dashboard/…`) | Reference file names | Module code |
|---|---|---|---|
| `crm` | `crm` (and the retired `sales`) · `dashboard/crm`, `dashboard/sales` | `api/crm.md`, `database/crm.md`, `code/backend-crm.md` | CRM |
| `products` (create) | `products` · `dashboard/products` | `api/products.md`, `database/products.md` | PRO |
| `rnd` | `rnd` · `dashboard/rnd` (calculators: overview level only) | `api/rnd.md`, `database/rnd.md` | RND |
| `design` | `design` · `dashboard/design` | `api/design.md`, `database/design.md` | DSN |
| `electrical` | `electrical` · `dashboard/electrical` | `api/electrical.md` | ELC |
| `hydraulic` | `hydraulic` · `dashboard/hydraulic` | `api/hydraulic.md` | HYD |
| `engineering` | `dashboard/engineering` (check what it covers) | – | ENG |
| `p2p`, `purchase`, `vendor` | `p2p` (+ vendor master shared with `accounts`) · `dashboard/p2p`, `dashboard/vendors` | `api/p2p.md`, `database/p2p.md` | P2P, VND |
| `store` | `store` · `dashboard/store` | `api/store.md`, `database/store.md` | STO |
| `quality` (create) | `quality` · `dashboard/quality` (live slice: incoming inspection; other tabs not live) | `api/quality.md` | QUA |
| `production` | `production` · `dashboard/production` | `api/production.md` | PRD |
| `maintenance` | `maintenance` · `dashboard/maintenance` | `api/maintenance.md` | MNT |
| `service-commissioning` | `erp` (machines, projects as sold units, service requests, visits, contracts, commissioning) · `dashboard/erp` | `api/erp.md`, `database/erp.md` | SVC |
| `finance` | `accounts` · `dashboard/finance` | `api/accounts.md`, `database/accounts.md` | FIN |
| `hr` | `hr` · `dashboard/hr` | `api/hr.md`, `database/hr.md` | HR |
| `projects` | `projects` · `dashboard/pm`, `dashboard/projects`, `dashboard/ongoing-projects` | `api/projects.md` | PRJ |
| `platform` | `main` (sign-in, users, roles), `organization` (company, departments, plants, workflows, security), `typing_assist`, `app/core`, `app/middleware` · `dashboard/organization`, `dashboard/users`, `dashboard/approvals` | `api/main.md`, `api/organization.md`, `database/main.md`, `database/organization.md` | PLT |
| `reports-documents` | managed documents, Word generation, SharePoint documents, reports | search `managed_documents`, `core/reporting` | RPT |

Reference file names are the area names in `docs/12-reference/api/` and `docs/12-reference/database/`; list those folders to confirm.

## 4. Module document set (four files per module, from the templates)
`overview.md`, `requirements.md`, `workflows.md`, `io.md`. Existing files in the module folder (`overview.md`, plans, notes) are inputs: fold the accurate parts in, keep their filenames where they still make sense, and mark superseded plans `Deprecated`.

Minimum depth per module:
- **Overview:** purpose and place in the core flow; screens (tabs as shown in the Role editor, see `permissions.md`); roles and grants; approvals; numbering; settings; dependencies on other modules; known limits.
- **Requirements:** at least 15 functional requirements with ids, business rules with ids, non-functional requirements (security, audit, performance, usability), acceptance criteria for the main ones, traceability to workflow step, screen or API and test file.
- **Workflows:** every main process as a Mermaid flowchart plus a step table (actor, action, system response, next), states and who may change them, approvals, exceptions with the real messages users see, notifications raised.
- **Inputs and outputs:** forms with fields and validations, imports (templates, columns, duplicate rules, limits), uploads, generated documents (Word first), reports and exports, notifications and emails.

## 5. Cross-cutting document identities
Use these ids for cross-cutting documents: `ERP-OVR-nnn` overview, `ERP-SRS-000` system SRS, `ERP-ARC-nnn`, `ERP-DB-nnn`, `ERP-API-nnn`, `ERP-UX-nnn`, `ERP-COD-nnn`, `ERP-CFG-nnn`, `ERP-SEC-nnn`, `ERP-QA-nnn`, `ERP-DEP-nnn`, `ERP-USR-nnn`, `ERP-ERR-nnn`, `ERP-BCP-nnn`, `ERP-CHG-nnn`, `ERP-TRB-nnn`, `ERP-MNT-nnn`, `ERP-INT-nnn`, `ERP-PRF-nnn`, `ERP-AUD-nnn`. Number from 001 inside your own set; keep the id of an existing document if it already has one.

## 6. What to return
A summary of at most 300 words: files created and updated (path and doc_id); counts of requirements, workflows and open points; **inconsistencies you found between code and existing documents or owner decisions**; code or product gaps worth the owner's attention; files you propose to deprecate. No long prose, no pasted document content.
