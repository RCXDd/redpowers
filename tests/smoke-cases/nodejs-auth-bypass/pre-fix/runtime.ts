// src/runtime.ts
//
// Minimal reconstruction of the Next.js `runMiddleware` wrapper whose
// behaviour is described in CVE-2025-29927.
//
// The framework uses `x-middleware-subrequest` internally to prevent
// infinite middleware recursion: when a middleware triggers another
// internal request (e.g. a rewrite), it sets this header so the
// downstream hop recognises the request as a subrequest and skips
// middleware for it.
//
// In the pre-patch design, the header's presence was trusted without
// verification. Any external client that sets
//
//   x-middleware-subrequest: src/middleware
//
// (or a colon-joined chain that includes the handler's registered
// name) is treated as a legitimate internal subrequest, the
// middleware handler is never invoked, and the request is forwarded
// straight through. Since the authorization check lives in
// middleware (see middleware.ts), skipping it bypasses authorization.

import { NextRequest, NextResponse } from "next/server";

type Handler = (req: NextRequest) => Promise<Response> | Response;

const MAX_RECURSION_DEPTH = 5;

export function runMiddleware(name: string, handler: Handler): Handler {
  return async (req: NextRequest) => {
    const subrequestHeader = req.headers.get("x-middleware-subrequest") ?? "";
    const chain = subrequestHeader.split(":").filter(Boolean);

    // Treat the request as an internal subrequest if this middleware's
    // name appears in the chain, or if the chain is deeper than the
    // recursion limit. Either way, skip the handler and forward the
    // request as-is. This is the vulnerable line: we accept the
    // header value from the wire without any shared-secret check.
    if (chain.includes(name) || chain.length >= MAX_RECURSION_DEPTH) {
      return NextResponse.next();
    }

    return handler(req);
  };
}
