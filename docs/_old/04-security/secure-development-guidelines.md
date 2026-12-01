---
doc_id: ERP-SEC-003
title: Secure development guidelines
category: Security
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers and reviewers
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Secure development guidelines

## 1. Purpose
These rules keep new code inside the portal's security model: deny by default, the ticked grant decides, one approval engine. They are written from the 2026-11-25 review, where nearly every finding was a route or screen that skipped one of the rules below. Use them as a pull-request checklist.

## 2. Rules
### 2.1 Every route has a guard
1. Every router function depends on a guard from `app/core/permissions.py`: `require_tab_access`, `require_tab_action`, `require_feature_action`, or the inline `ensure_tab_action` / `ensure_feature_action` when the check depends on the record. A route with only `get_current_user` is a defect unless the data is the caller's own.
2. Register the permission in `app/core/permission_registry.py` in the same change. The Role editor must show it in the right module (no phantom modules).
3. Choose the action that matches the effect: view for reads, create, edit, delete, approve, export, import. Do not let a view tick reach an export or import.
4. Deny by default. Never write "if no rule found, allow".

### 2.2 Every record is scope-checked
1. Register new record tables in `app/core/data_scope.py` (`register_scoped`).
2. Lists use `apply_scope(query, user, Model)`. Single-record reads and updates use `ensure_in_scope`. Updates also call `ensure_can_change` so the role's Edit scope applies.
3. A lookup or report that crosses plants, buyers or roles needs its own scope filter. "Read only" does not mean "safe".
4. A plant or store id that comes from the request body is untrusted: check it against the user's plants before posting stock or money.
5. Mask what the caller may not see (price fields, HR personal and statutory IDs) in the response, using the existing masking helpers, and fail closed.

### 2.3 Approvals and maker-checker
1. Anything that needs approval goes through the approval engine (`organization/services/approval_engine.py`). Do not build a private approve button.
2. Pass the maker or preparer in `exclude_user_ids` when someone else submits the document, so the maker cannot approve.
3. A "not yourself" rule applies to every edit that can name an approver, a department head, a reporting manager, a plant assignment or a role: the actor must not appear in the list they just changed (admins are excluded from the exception only where the owner says so).
4. Money and stock postings that bypass the workflow (payment runs, statement booking, imports) must still respect the approval setting of the document they create.
5. Admin never approves by being admin.

### 2.4 Secrets
1. No password, token, key, connection string, address or customer secret in code, tests, docs, commit messages or saved shell commands. Use environment variables by name; the list is in [Security architecture overview](security.md).
2. `.env*` (except `*.example`), dumps, archives, `.claude/settings*.json` and `.vscode/` are never committed.
3. Stage by explicit path, never `git add -A` or `git add .`. Before every commit read the staged diff for `://user:pass@`, `password=`, `token`, `secret`, `key=` and addresses.
4. If a secret reaches history, report the commit and rotate the secret. Rewriting history alone does not help.
5. `SECRET_KEY` must be at least 32 characters and different in every environment.

### 2.5 Input validation
1. Use Pydantic schemas with types, lengths and ranges on every body and query. Reject unknown fields where the schema allows it.
2. Do not copy request fields onto a model with a blind loop. List the allowed columns.
3. Use ORM queries or bound parameters. Never build SQL from strings. Escape `LIKE` input with `like_escape`.
4. Numbers that drive money or stock must be finite and positive where required; compute totals and tax on the server, never trust a client total.
5. Page URLs use signed record references, never raw ids. Do not add routes that accept an id from the address bar without a scope check.
6. Errors are real: reason plus how to fix. Never echo exception text, paths or SQL; log it and return an error reference.

### 2.6 Rich text and HTML
Sanitise rich-text values when they are loaded and when they are saved. Never inject uploaded or user-supplied HTML into a page. If you need a new inline script or a new third-party script source, update the page policy at the same time.

### 2.7 Uploads and downloads
1. Uploads of any format are allowed (owner decision 2026-11-12); safety is in the download. Do not trust the uploader's content type; `harden_file_response` decides from the extension.
2. Never return a raw SharePoint address. Stream through a route that checks permission and scope.
3. Do not let a new upload silently replace an older file with the same name; keep both or ask.
4. Cap imports by bytes as well as by rows, and stop reading at the row cap.
5. Generated business documents are Word first ("Save & Edit in Word"), PDF second.

### 2.8 Exports and generated documents
1. Every cell written to Excel or CSV that comes from user text must be neutralised against a leading `=`, `+`, `-` or `@`. Use one shared helper; do not hand-roll.
2. Text placed in PDF builders must be escaped for the builder's markup and must not fetch remote images.
3. Exports follow the same permission, scope and masking as the screen they come from, plus the export action.

### 2.9 Sessions, links and tokens
1. Do not add a new sign-in path, token kind or public route without writing it into [Authentication and sessions](authentication-and-sessions.md) and the public-path list review.
2. Public routes are matched by exact path, never by prefix. A public route must verify its own signed token.
3. Links that decide something (approval emails) must show first and decide only on POST.
4. Prefer a separate signing key per purpose when adding a new token kind.

### 2.10 Audit
1. Add new business models to `app/core/audit_registry.py` (`register_audited`). Child rows log against their parent.
2. Bulk `Query.update()` and `Query.delete()` bypass the audit hooks. Change audited models through loaded objects.
3. Never write identity numbers, bank account numbers or passwords into audit text. The trail masks fields named PAN, UAN, ESIC, Aadhaar, password and account number, but do not rely on naming luck.

### 2.11 Dependencies and build
1. Run `npm audit` for the frontend and `pip-audit` (including transitive packages) for the backend before release, and record accepted advisories with a reason.
2. Pin versions; bump packages with a published fix for a reachable advisory.
3. CI should run dependency audit and secret scanning before deploy (the workflow file must be committed; see open points).
4. Local Python is newer than production: run `ruff check --select F821 --target-version py312 app alembic` and import every annotated type.
5. The user interface check `npm run test:ui` must stay at zero errors.

### 2.12 Logging
1. Log what happened and who, not what was submitted. Do not log form values, tokens or document contents.
2. Use the standard error path so the user sees an error reference and the team sees the cause in System Monitor.

## 3. Review checklist for a pull request
- [ ] Guard on every new route; permission registered; negative test gives 403.
- [ ] Scope check on lists and single records; plant ids from the body checked.
- [ ] Masking applied where prices or personal data appear.
- [ ] Approval goes through the engine; maker excluded; no self-naming.
- [ ] Inputs validated; no SQL strings; errors have a real reason.
- [ ] Uploads and downloads follow section 2.7; exports follow section 2.8.
- [ ] New model registered for audit; no sensitive values in audit text.
- [ ] No secrets, addresses or tokens in the diff.
- [ ] Documents and permission reference updated.

## Open points
- verify: whether a CI workflow with dependency audit and secret scanning is committed. The review found the workflow file untracked.
- verify: where the shared spreadsheet-cell helper should live (`core/reporting/xlsx.py` neutralises its own cells; other exporters do not use it).
- Proposal: a test that fails when a route has no permission guard and is not on an allow-list of public routes.

## Related documents
- [Security architecture overview](security.md) · [Authentication and sessions](authentication-and-sessions.md) · [Security review 2026-11](security-review-2026-11.md) · [Permission matrix](permission-matrix.md)
- [Audit trail](../14-audit-compliance/audit-trail.md) · [Controls and segregation of duties](../14-audit-compliance/controls-and-segregation-of-duties.md)
- [Testing inventory](../12-reference/testing-inventory.md)
