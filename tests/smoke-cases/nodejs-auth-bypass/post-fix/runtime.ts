// src/runtime.ts
//
// Post-patch runMiddleware wrapper for CVE-2025-29927.
//
// x-middleware-subrequest is still used internally to prevent
// infinite middleware recursion, but the header value is now paired
// with a process-generated nonce (SUBREQUEST_NONCE). A header whose
// nonce does not match the process-local value is treated as
// attacker-controlled and ignored — the middleware handler runs
// normally and authorization is enforced.

import { NextRequest, NextResponse } from "next/server";
import { randomBytes } from "crypto";

type Handler = (req: NextRequest) => Promise<Response> | Response;

const MAX_RECURSION_DEPTH = 5;

// Generated once at process start. Not derivable from the wire.
const SUBREQUEST_NONCE = randomBytes(16).toString("hex");

export function runMiddleware(name: string, handler: Handler): Handler {
  return async (req: NextRequest) => {
    const subrequestHeader = req.headers.get("x-middleware-subrequest") ?? "";
    const [nonce, chainRaw = ""] = subrequestHeader.split("|", 2);
    const chain = chainRaw.split(":").filter(Boolean);

    // Only honour the subrequest marker if the nonce matches the
    // process-local value. Otherwise treat the header as foreign and
    // run the handler normally.
    const isTrustedSubrequest = nonce === SUBREQUEST_NONCE;

    if (isTrustedSubrequest) {
      if (chain.includes(name) || chain.length >= MAX_RECURSION_DEPTH) {
        return NextResponse.next();
      }
    }

    return handler(req);
  };
}
