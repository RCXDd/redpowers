"""weasyprint/urls.py — post-patch default URL fetcher.

CVE-2025-68616 fix: the default fetcher no longer follows HTTP 3xx
redirects. Embedders that checked the initial URL against an SSRF
allowlist can now rely on the fetcher to honour the URL they handed
it; a redirect response is returned to the caller (or raised) rather
than silently chased.

Callers that *want* redirect-following must opt in via the richer
URLFetcher class and provide their own per-hop validation callback.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from typing import Dict, Optional

ALLOWED_PROTOCOLS = ("http", "https", "data", "file")


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse to follow 3xx responses.

    urllib's default redirect handler is replaced with this one so the
    fetcher never transparently hops to an address the caller did not
    vet.
    """

    def http_error_301(self, req, fp, code, msg, headers):
        raise urllib.error.HTTPError(
            req.full_url, code, "Redirects are not followed by default_url_fetcher", headers, fp
        )

    http_error_302 = http_error_301
    http_error_303 = http_error_301
    http_error_307 = http_error_301
    http_error_308 = http_error_301


_OPENER = urllib.request.build_opener(_NoRedirectHandler())


def default_url_fetcher(
    url: str,
    timeout: int = 10,
    ssl_context=None,
    http_headers: Optional[Dict[str, str]] = None,
) -> Dict[str, object]:
    """Fetch *url* without following redirects.

    The caller's SSRF policy is assumed to have already vetted *url*.
    Because we refuse redirects, the response is always from exactly
    the URL the caller vetted.
    """
    if not any(url.startswith(f"{p}:") for p in ALLOWED_PROTOCOLS):
        raise ValueError(f"URL protocol not allowed: {url!r}")

    request = urllib.request.Request(url, headers=http_headers or {})
    response = _OPENER.open(request, timeout=timeout)
    return {
        "string": response.read(),
        "mime_type": response.headers.get_content_type(),
        "redirected_url": response.geturl(),
    }
