# Code reference (backend): ai_assistant

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/ai_assistant/routes.py`

Local AI assistant proxy: /ai/status, /ai/chat and /ai/ocr.

- class `ChatRequest(BaseModel)`: 
- class `ChatResponse(BaseModel)`: 
- `ai_status(user: User=Depends(get_current_user))`: 
- `ai_chat(payload: ChatRequest, user: User=Depends(get_current_user))`: 
- class `OcrResponse(BaseModel)`: 
- `ai_ocr(file: UploadFile=File(...), user: User=Depends(get_current_user))`: Read the text of a PNG/JPEG picture or a PDF (bill, invoice, PO, label). Nothing is stored.
- _7 private name(s) not listed_

