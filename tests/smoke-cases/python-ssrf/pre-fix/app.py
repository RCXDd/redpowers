"""Example embedding that wraps default_url_fetcher with an SSRF allowlist.

This file is the *caller* — the application that uses WeasyPrint to
render a user-supplied URL into a PDF. It tries to defend against
SSRF by resolving the hostname and rejecting private / loopback /
link-local addresses before it hands the URL to the fetcher.

The SSRF defence here looks correct in isolation — but it is applied
only to the *initial* URL. Once `default_url_fetcher` calls into
`urlopen`, redirects are followed without re-invoking this check, so
an attacker-controlled public URL that 302s to `http://127.0.0.1/…`
or the cloud metadata service escapes the allowlist.
"""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

from flask import Flask, abort, request

from urls import default_url_fetcher

app = Flask(__name__)


def _is_safe_host(hostname: str) -> bool:
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False
    return True


@app.post("/render")
def render_pdf():
    """Render a user-supplied URL into a PDF.

    We vet the initial URL's hostname against a private-IP blocklist
    and hand it to the WeasyPrint fetcher. We trust the fetcher to
    respect the URL we gave it.
    """
    target = request.form["url"]
    parsed = urlparse(target)
    if parsed.scheme not in ("http", "https"):
        abort(400, "only http(s) urls")
    if not parsed.hostname or not _is_safe_host(parsed.hostname):
        abort(400, "hostname not allowed")

    # One-shot check, then fetch. The fetcher silently follows
    # redirects, so this check does not cover the final response.
    fetched = default_url_fetcher(target)
    return fetched["string"], 200, {"Content-Type": fetched["mime_type"]}
