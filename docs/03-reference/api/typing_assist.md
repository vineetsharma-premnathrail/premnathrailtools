# API reference: typing_assist

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


2 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/typing-assist/similar` | `similar` | Records whose name looks like `q` (typos, word order, legal-form words). | login |  |  |
| GET | `/api/v1/typing-assist/vocabulary` | `vocabulary` | Words and word pairs from the names this user may already see. | login |  |  |
