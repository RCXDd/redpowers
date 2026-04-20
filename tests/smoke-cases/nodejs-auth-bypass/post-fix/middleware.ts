// src/middleware.ts
//
// Edge middleware that gates /admin/** behind a session cookie. The
// authorization check lives in this middleware — there is no per-route
// guard downstream, so if the middleware is bypassed the admin pages
// are served with no auth at all.
//
// This is the post-patch version. The fix lives in runtime.ts: the
// x-middleware-subrequest header is now validated against a process-
// generated nonce, so an external client cannot forge it.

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

export default runMiddleware("src/middleware", middleware);
