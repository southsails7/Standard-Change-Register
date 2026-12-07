import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { AppRoutes } from "../src/routes/AppRoutes";
import { renderWithProviders } from "./renderWithProviders";

/** Makes fetch resolve with `body` and HTTP `status`. */
function mockFetch(body: unknown, status = 200) {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue(
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    }),
  );
}

describe("home page", () => {
  it("shows the service as running when the API is healthy", async () => {
    mockFetch({ status: "ok", database: "ok", version: "abc123" });

    renderWithProviders(<AppRoutes />);

    expect(
      screen.getByRole("heading", { level: 1, name: /hello from the standard/i }),
    ).toBeInTheDocument();
    expect(await screen.findByText(/service is running/i)).toHaveTextContent("abc123");
    expect(document.title).toBe("Home - Standard Change Register");
  });

  it("shows an error alert when the API is unavailable", async () => {
    mockFetch({ status: "degraded", database: "unreachable", version: "x" }, 503);

    renderWithProviders(<AppRoutes />);

    expect(await screen.findByRole("alert")).toHaveTextContent(/service is unavailable/i);
  });
});

describe("unknown routes", () => {
  it("shows the Page not found page with a link home", () => {
    renderWithProviders(<AppRoutes />, "/no/such/page");

    expect(
      screen.getByRole("heading", { level: 1, name: "Page not found" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /go to the home page/i })).toHaveAttribute(
      "href",
      "/",
    );
    expect(document.title).toBe("Page not found - Standard Change Register");
  });
});
