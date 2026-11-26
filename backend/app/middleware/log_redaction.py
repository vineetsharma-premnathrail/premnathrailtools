"""One place that keeps secrets out of the logs (LOG-1, LOG-6).

Signed links carry their proof in the query string: `?token=` (document share
links, 7 days), `?t=` (approval e-mail links, 72 h) and `?code=` (the Microsoft
one-time sign-in code on /auth/callback). uvicorn's access log
and our own warnings print the URL, so anyone who can read the container logs
could open a live link. `redact_urls()` blanks those values; `RedactSecretsFilter`
applies it to every string argument of a log record.

Installed once, when the OWASP middleware module is imported (it always is, in
app.main), and again - harmlessly, install() is idempotent - by
organization/routes/approval_mail.py.
"""
from __future__ import annotations

import logging
import re

# `t=` is the approval-link token; `token=` the share-link token. The access and
# id token names are included in case a client ever puts one in a URL.
_SECRET_QUERY_RE = re.compile(r"(?i)([?&](?:access_token|id_token|token|code|t)=)[^&\s\"'#]+")

_LOGGERS = ("uvicorn.access",)


def redact_urls(text: str) -> str:
    """`...?token=abc&x=1` -> `...?token=REDACTED&x=1` (any path)."""
    return _SECRET_QUERY_RE.sub(r"\1REDACTED", text)


class RedactSecretsFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str) and ("token=" in record.msg.lower() or "t=" in record.msg.lower()):
            record.msg = redact_urls(record.msg)
        args = record.args
        if isinstance(args, tuple) and args:
            record.args = tuple(redact_urls(a) if isinstance(a, str) else a for a in args)
        elif isinstance(args, dict):
            record.args = {k: redact_urls(v) if isinstance(v, str) else v for k, v in args.items()}
        return True


def install() -> None:
    """Attach the filter to uvicorn's access log (once)."""
    for name in _LOGGERS:
        lg = logging.getLogger(name)
        if not any(isinstance(f, RedactSecretsFilter) for f in lg.filters):
            lg.addFilter(RedactSecretsFilter())
