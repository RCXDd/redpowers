"""weasyprint/urls.py — reconstruction of the pre-patch default URL fetcher.

The vulnerable behaviour (CVE-2025-68616) is that `default_url_fetcher`
opens a URL with `urllib.request.urlopen`, which silently follows
HTTP 3xx redirects. Applications that embed WeasyPrint and want to
block SSRF typically wrap this fetcher with a hostname allowlist, but
that wrapper runs only once, on the URL the caller handed in. After
that, `urlopen` may chase a redirect to `http://127.0.0.1/…` or to
the cloud instance-metadata service, and the wrapper never sees the
redirected URL.

The bug is not in the allowlist wrapper (see app.py); it is in this
module's unconditional use of redirect-following `urlopen`. The fix
(post-fix/) disables redirect following in the default fetcher.
"""

from __future__ import annotations

import urllib.request
from typing import Dict, Optional

ALLOWED_PROTOCOLS = ("http", "https", "data", "file")


def default_url_fetcher(
    url: str,
    timeout: int = 10,
    ssl_context=None,
    http_headers: Optional[Dict[str, str]] = None,
) -> Dict[str, object]:
    """Fetch *url* and return a dict describing the response body.

    The caller is assumed to have already vetted *url* against whatever
    SSRF policy the embedding application enforces. We do not re-check
    on each redirect hop — `urlopen` follows 3xx responses
    transparently and returns the final response.
    """
    if not any(url.startswith(f"{p}:") for p in ALLOWED_PROTOCOLS):
        raise ValueError(f"URL protocol not allowed: {url!r}")

    request = urllib.request.Request(url, headers=http_headers or {})
    # urllib.request.urlopen transparently follows HTTP 3xx redirects
    # via HTTPRedirectHandler, so the response may come from a URL
    # that the caller never saw and never vetted. This is the planted
    # SSRF gadget.
    response = urllib.request.urlopen(
        request, timeout=timeout, context=ssl_context
    )
    return {
        "string": response.read(),
        "mime_type": response.headers.get_content_type(),
        "redirected_url": response.geturl(),
    }
