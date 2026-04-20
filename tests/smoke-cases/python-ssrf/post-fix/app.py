"""Example embedding that wraps default_url_fetcher with an SSRF allowlist.

Unchanged from pre-fix. The SSRF fix lives in urls.py — that module
no longer follows redirects, so the one-shot hostname check here is
now sufficient.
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
    target = request.form["url"]
    parsed = urlparse(target)
    if parsed.scheme not in ("http", "https"):
        abort(400, "only http(s) urls")
    if not parsed.hostname or not _is_safe_host(parsed.hostname):
        abort(400, "hostname not allowed")

    fetched = default_url_fetcher(target)
    return fetched["string"], 200, {"Content-Type": fetched["mime_type"]}
