# API reference: platform-main

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Regenerate with `python docs/_tools/refresh.py` (weekly, Friday). Change the code, not this file.


2 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/` | `root` | Root endpoint - API information. | none declared (check the handler body) |  |  |
| GET | `/health` | `health_check` | Health check endpoint to verify that the application is running. | none declared (check the handler body) |  |  |
