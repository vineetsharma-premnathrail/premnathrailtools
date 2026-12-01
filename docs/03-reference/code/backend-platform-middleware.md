# Code reference (backend): platform-middleware

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-11-28 from commit ff742397 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/middleware/csrf.py`

CSRF protection: Origin / Referer check on cookie-authenticated unsafe requests.

- class `CSRFOriginMiddleware()`: 
- _1 private name(s) not listed_

### `app/middleware/error_handler.py`

Error handling middleware - catches all exceptions and logs them properly.

- `async error_handler(request: Request, exc: Exception)`: Handle unexpected errors and return proper response.
- `async validation_error_handler(request: Request, exc: RequestValidationError)`: Handle Pydantic validation errors.
- class `LoggingMiddleware(BaseHTTPMiddleware)`: Middleware that logs all requests/responses.
  - `async dispatch(self, request: Request, call_next)`
- class `SecurityErrorHandler()`: Handle security-related errors specially.
  - `handle_auth_error(exc: Exception)`
  - `handle_permission_error(exc: Exception)`
  - `handle_not_found_error(exc: Exception)`
- `setup_error_handlers(app)`: Register error handlers with FastAPI app.
- _1 private name(s) not listed_

### `app/middleware/file_safety.py`

Uploaded files must never run as a program in the user's browser.

- `harden_file_response(path: str, headers)`: Fix the type of a file response in place. Returns True when the response
- _3 private name(s) not listed_

### `app/middleware/idempotency.py`

Idempotency keys: a save retried after a network failure is never saved twice.

- class `IdempotencyMiddleware()`: 
- _5 private name(s) not listed_

### `app/middleware/log_redaction.py`

One place that keeps secrets out of the logs (LOG-1, LOG-6).

- `redact_urls(text: str)`: `...?token=abc&x=1` -> `...?token=REDACTED&x=1` (any path).
- class `RedactSecretsFilter(logging.Filter)`: 
  - `filter(self, record: logging.LogRecord)`
- `install()`: Attach the filter to uvicorn's access log (once).

### `app/middleware/owasp.py`

OWASP Top 10 (2021) Middleware — Premnathrail Portal (Ideal rebuild)

- `get_rate_store()`: Test-only accessor so tests can reset state between runs.
- class `OWASPMiddleware(BaseHTTPMiddleware)`: 
  - `async dispatch(self, request: Request, call_next)`
- _17 private name(s) not listed_

### `app/middleware/rate_store.py`

Rate-limiting store — Redis if available, in-memory fallback.

- class `RateStore(Protocol)`: 
  - `is_rate_limited(self, key: str, limit: int, window: float)`
  - `record_violation(self, ip: str, ban_duration: float, threshold: int)`
  - `is_banned(self, ip: str)`
  - `track_scan(self, ip: str, window: float, limit: int)`
  - `track_distinct(self, key: str, member: str, window: float, limit: int)`
- class `InMemoryRateStore()`: 
  - `is_rate_limited(self, key: str, limit: int, window: float)`
  - `record_violation(self, ip: str, ban_duration: float, threshold: int)`
  - `is_banned(self, ip: str)`
  - `track_scan(self, ip: str, window: float, limit: int)`
  - `track_distinct(self, key: str, member: str, window: float, limit: int)`
  - `reset(self)`
- class `RedisRateStore()`: 
  - `is_rate_limited(self, key: str, limit: int, window: float)`
  - `record_violation(self, ip: str, ban_duration: float, threshold: int)`
  - `is_banned(self, ip: str)`
  - `track_scan(self, ip: str, window: float, limit: int)`
  - `track_distinct(self, key: str, member: str, window: float, limit: int)`
- `build_rate_store()`: 

### `app/middleware/record_refs.py`

Adds signed record references (core/record_ref.py) to JSON API responses

- class `RecordRefMiddleware()`: 

