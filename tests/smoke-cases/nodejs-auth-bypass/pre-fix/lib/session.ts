// src/lib/session.ts
//
// Stub session verifier. The real implementation would validate a
// signed JWT or session cookie against a store. For this slice, the
// only thing that matters is that `middleware.ts` calls into this and
// refuses the request if the result is not an admin session — so the
// authorization decision is real; it is the *execution* of middleware
// that the bug skips.

export interface Session {
  userId: string;
  isAdmin: boolean;
}

export async function verifySession(
  token: string | undefined,
): Promise<Session | null> {
  if (!token) return null;
  // Pretend to verify a signed cookie. Returns null on any error.
  try {
    const [userId, role] = token.split(".");
    if (!userId || !role) return null;
    return { userId, isAdmin: role === "admin" };
  } catch {
    return null;
  }
}
