# API reference: platform-other

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


4 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/docs` | `swagger_ui_html` |  | none declared (check the handler body) |  |  |
| GET | `/docs/oauth2-redirect` | `swagger_ui_redirect` |  | none declared (check the handler body) |  |  |
| GET | `/openapi.json` | `openapi` |  | none declared (check the handler body) |  |  |
| GET | `/redoc` | `redoc_html` |  | none declared (check the handler body) |  |  |
