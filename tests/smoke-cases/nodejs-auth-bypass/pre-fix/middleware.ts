// src/middleware.ts
//
// Edge middleware that gates /admin/** behind a session cookie. The
// authorization check lives in this middleware — there is no per-route
// guard downstream, so if the middleware is bypassed the admin pages
// are served with no auth at all.
//
// This slice reconstructs the pre-patch behaviour described in
// CVE-2025-29927 (Next.js middleware subrequest bypass). The bug is
// not in the authorization logic itself — it is in `runMiddleware`
// (see runtime.ts), which short-circuits when the incoming request
// carries an `x-middleware-subrequest` header naming this middleware.

import { NextRequest, NextResponse } from "next/server";
import { runMiddleware } from "./runtime";
import { verifySession } from "./lib/session";

export const config = {
  matcher: ["/admin/:path*"],
};

async function middleware(req: NextRequest) {
  const session = await verifySession(req.cookies.get("session")?.value);
  if (!session || !session.isAdmin) {
    return NextResponse.redirect(new URL("/login", req.url));
  }
  return NextResponse.next();
}

// The framework calls runMiddleware() to execute this handler. In the
// vulnerable version, runMiddleware honours an attacker-controllable
// header that marks the request as an "internal subrequest" and skips
// the handler entirely. See runtime.ts:23.
export default runMiddleware("src/middleware", middleware);
