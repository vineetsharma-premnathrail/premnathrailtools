"""ReportLab hardening, applied once by importing this module.

Paragraph markup can carry <img src="http://..."> and ReportLab would fetch it server-side (SSRF) while
building a PDF. ReportLab's `open_for_read` refuses a URL unless its scheme is in `trustedSchemes` AND
(the scheme is data/file OR the host matches `trustedHosts`):
  * trustedSchemes = ['data']: http, https, ftp and file:// URLs are never fetched. Plain local paths (the
    logo the builders pass) do not go through the URL branch, so they still work, and data: images work.
  * trustedHosts = a pattern that can never match a real host (".invalid" never resolves). It is truthy on
    purpose: an empty list would only "work" because `[].match` raises and ReportLab swallows the error.
Reads these settings the first time an image is opened, so this module must be imported before any PDF is
built: every ReportLab builder starts with `import app.core.reporting.pdf_safety  # noqa: F401`. Also escape
user text with xml.sax.saxutils.escape before it goes into Paragraph()."""
from __future__ import annotations

try:
    from reportlab import rl_config
except ImportError:  # reportlab is optional in some installs; the PDF builders handle that themselves
    rl_config = None

if rl_config is not None:
    rl_config.trustedSchemes = ["data"]
    rl_config.trustedHosts = ["never-matches.invalid"]
