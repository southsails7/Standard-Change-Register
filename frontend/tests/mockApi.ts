// Test helper: replaces fetch with a fake API defined per test.
import { vi } from "vitest";

export interface MockResponse {
  status?: number;
  body: unknown;
}

/** Handler for one "METHOD /path" key; may inspect the request. */
export type MockHandler = MockResponse | ((init: RequestInit) => MockResponse);

const CSRF: MockResponse = { body: { csrf_token: "test-token" } };
export const SIGNED_OUT: MockResponse = {
  status: 401,
  body: { error: { code: "UNAUTHENTICATED", message: "Please sign in to continue." } },
};

/** Installs a fake fetch. Keys look like "POST /api/auth/login". The CSRF
 *  endpoint is provided automatically. Unknown routes return a 404 envelope.
 *  Returns the spy so tests can inspect calls. */
export function mockApi(routes: Record<string, MockHandler>) {
  const table: Record<string, MockHandler> = { "GET /api/auth/csrf": CSRF, ...routes };
  return vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init = {}) => {
    const key = `${init.method ?? "GET"} ${String(input)}`;
    const handler = table[key];
    const result: MockResponse = handler
      ? typeof handler === "function"
        ? handler(init)
        : handler
      : { status: 404, body: { error: { code: "NOT_FOUND", message: key } } };
    return new Response(JSON.stringify(result.body), {
      status: result.status ?? 200,
      headers: { "Content-Type": "application/json" },
    });
  });
}

/** An engineer with no change requests yet (the list's first page). */
export const EMPTY_LIST: Record<string, MockHandler> = {
  "GET /api/change-requests?page=1&page_size=20": {
    body: { items: [], total: 0, page: 1, page_size: 20, pages: 1 },
  },
};

export const ENGINEER = {
  id: 1,
  name: "Alice W",
  email: "alice.w@standardchangeregister.com",
  role: "engineer",
} as const;
