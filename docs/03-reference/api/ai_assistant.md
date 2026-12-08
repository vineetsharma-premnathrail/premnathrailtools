# API reference: ai_assistant

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


3 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| POST | `/api/v1/ai/chat` | `ai_chat` |  | login | ChatRequest | ChatResponse |
| POST | `/api/v1/ai/ocr` | `ai_ocr` | Read the text of a PNG/JPEG picture or a PDF (bill, invoice, PO, label). Nothing is store… | login | UploadFile | OcrResponse |
| GET | `/api/v1/ai/status` | `ai_status` |  | login |  |  |
