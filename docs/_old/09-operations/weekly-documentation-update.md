---
doc_id: ERP-GOV-003
title: Weekly documentation update (Friday runbook)
category: Governance
status: Current
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Documentation owners, developers
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Weekly documentation update (Friday runbook)

## 1. Purpose
Keep the documentation set equal to the system. The cycle is short because most of the effort is automated: reference documents are generated from the code, and the change draft is built from Git.

## 2. Schedule and ownership
| Item | Value |
|---|---|
| When | Every Friday (any time in the working day) |
| Owner | Project Lead; module authors update their own module documents |
| Time needed | About 30 minutes when nothing structural changed |
| Standard | [Documentation standard](../DOCUMENT_CONTROL.md) |

## 3. Procedure
1. **Pull the latest code** and make sure the working tree is the version to document.
2. **Run the refresh.** From the repository root:
   ```text
   python docs/_tools/refresh.py
   ```
   It regenerates `docs/12-reference`, writes `docs/releases/weekly/<date>.md`, rebuilds `docs/INDEX.md` and runs the checker. Stop and fix if the checker reports a possible secret (exit code 1).
3. **Read the weekly draft.** Section "Modules touched" lists the module documents to review. Section "New migrations" lists schema changes. Section "Security-relevant commits" needs a manual look.
4. **Update the change log.** Copy the accepted items, rewritten in business words, into [Change log](changelog.md) as a new section for this Friday (Added, Changed, Fixed, Security, Database migrations). If a version shipped, create `docs/releases/vX.Y.md` from the previous release note.
5. **Update the module documents** for every module in the list: `overview.md`, `requirements.md` (new or changed requirements keep their ids; never reuse an id), `workflows.md`, `io.md`. Set `last_verified` to today. Update `status` to `Current` only after the facts were checked in the code.
6. **Update the narrative documents** the week's work touched (security, architecture, deployment, operations, user and admin manuals). Check the "Overdue for review" table in `docs/INDEX.md` and clear what is due.
7. **Record decisions.** A lasting design decision gets an ADR in `docs/11-decisions` (new number, supersede the old one, never edit an accepted one).
8. **Re-run the checks:** `python docs/_tools/check_docs.py --strict`. Fix broken links, missing headers and wording problems.
9. **Optional distributable copy:** `python docs/_tools/refresh.py --pack` builds the PDF pack in `docs/_build/pdf` (the folder is not committed).
10. **Commit the documentation** by explicit path (never `git add .`). Documentation rides with the next normal push. Do not push on the same day only for documentation unless the owner agrees: a push to main is a production deploy.

## 4. Checklist
- [ ] Refresh ran without errors; checker reports no secrets.
- [ ] Weekly draft reviewed; change log updated.
- [ ] Every touched module's four documents reviewed and `last_verified` updated.
- [ ] Known issues register updated ([Troubleshooting and known issues](troubleshooting-and-known-issues.md)).
- [ ] Backup status confirmed and noted ([Backup and restore](../07-deployment/backup-restore.md)).
- [ ] Overdue documents cleared or given a new date and owner.
- [ ] ADR written for any lasting decision.
- [ ] Documentation staged by explicit path.

## 5. Roles
| Role | Duty on Friday |
|---|---|
| Project Lead | Runs the refresh, approves status changes, decides open points |
| Module author | Updates module documents for the week's changes |
| Reviewer | Spot-checks three changed statements against the code |

## 6. Quality gates
A document may move to `Current` only when: header complete, facts verified, no secrets or addresses, links resolve, open points listed. The checker enforces the mechanical part; the reviewer enforces the facts.

## Open points
- verify: choose the standing day and time and the named module authors.
- verify: decide whether the PDF pack is shared with management weekly or monthly.

## Related documents
- [Documentation standard](../DOCUMENT_CONTROL.md) · [Tools](../_tools/README.md) · [Change log](changelog.md) · [Documentation index](../INDEX.md)
