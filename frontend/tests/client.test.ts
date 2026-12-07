import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError, apiGet, apiPost, clearCsrfToken } from "../src/api/client";
import { mockApi } from "./mockApi";

beforeEach(() => clearCsrfToken());

describe("API client", () => {
  it("returns parsed JSON for a successful GET", async () => {
    mockApi({ "GET /api/thing": { body: { ok: true } } });

    await expect(apiGet("/api/thing")).resolves.toEqual({ ok: true });
  });

  it("throws ApiError carrying the server's envelope", async () => {
    mockApi({
      "GET /api/thing": {
        status: 422,
        body: {
          error: { code: "VALIDATION_ERROR", message: "Bad", fields: { title: "Short" } },
        },
      },
    });

    const error = await apiGet("/api/thing").catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 422,
      code: "VALIDATION_ERROR",
      message: "Bad",
      fields: { title: "Short" },
    });
  });

  it("reports a network failure in plain English", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));

    await expect(apiGet("/api/thing")).rejects.toMatchObject({
      status: 0,
      code: "NETWORK_ERROR",
    });
  });

  it("sends the CSRF token and caches it between requests", async () => {
    const spy = mockApi({ "POST /api/thing": { body: { ok: true } } });

    await apiPost("/api/thing", { a: 1 });
    await apiPost("/api/thing", { a: 2 });

    const csrfCalls = spy.mock.calls.filter(([url]) => url === "/api/auth/csrf");
    expect(csrfCalls).toHaveLength(1);
    expect(spy.mock.calls[1]?.[1]).toMatchObject({
      method: "POST",
      body: '{"a":1}',
      headers: { "X-CSRFToken": "test-token", "Content-Type": "application/json" },
    });
  });

  it("refreshes an expired CSRF token and retries once", async () => {
    let attempts = 0;
    const spy = mockApi({
      "POST /api/thing": () => {
        attempts += 1;
        return attempts === 1
          ? {
              status: 400,
              body: { error: { code: "CSRF_FAILED", message: "Session expired" } },
            }
          : { body: { ok: true } };
      },
    });

    await expect(apiPost("/api/thing")).resolves.toEqual({ ok: true });
    expect(spy.mock.calls.filter(([url]) => url === "/api/auth/csrf")).toHaveLength(2);
  });
});
