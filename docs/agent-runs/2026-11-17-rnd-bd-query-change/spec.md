# R&D <-> BD: questions pause R&D's clock; requirement change = confirmed revision

Owner decisions (chat, 2026-11-17). Core flow: BD -> R&D.

## 1. More-info question (no revision)
- R&D "Ask BD for more details" creates a row in `crm_rnd_request_queries`; the request stays `open`.
- While a question is unanswered: `waiting_on = 'bd'`, `is_late = false` (R&D never overdue), R&D banner
  "Waiting for BD to send the details" (purple/grey, "asked on <date> · waiting N days"), CRM banner
  "R&D is waiting for your response" with the question.
- BD "Reply to R&D": answer (>= 10 chars), channel portal|phone|email|meeting, optional files, R&D's new
  due date (>= today IST, required). Same request, `due_date` replaced, R&D notified (bell+Teams+email).
- R&D fallback: final response while a question is open needs `bd_told_channel` + `bd_told_note`
  (>= 10 chars); the question is closed with answered_side='rnd'. No delay reason while waiting.
- Several question/answer pairs per request; shown as a thread.

## 2. Requirement change (confirmed revision)
- Inquiry Customer Requirement (product_spec + each additional product's product_spec) is locked in the
  normal Edit once sent to R&D (any send not withdrawn). Changing it = "Change requirement" popup:
  old vs new text, reason customer_changed|bd_correction|other (+note; note required for other),
  R&D due date, remarks, docs -> new revision sent to R&D (same email/notify as a send).
- Correction mode: typo fix in the SAME revision, allowed only while the latest revision is
  `submitted` (not accepted). Audit "corrected before R&D accepted"; R&D notified; no due-date change.
- Every re-send (inquiry or tender) needs change_reason; stored on the revision.
- Answering a question never goes through re-send.

## 3. R&D sees a new revision
- Notification on new revision names the revision, reason and note.
- R&D list row: `new_revision` badge (latest revision R1+ still `submitted`), `waiting_on_bd` chip.
- R&D page: banner "BD sent R2 on <date> · Reason: ...", changed fields old vs new, Accept / Return.

Deferred: reminder to BD when a question stays unanswered.
