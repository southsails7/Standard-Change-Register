import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ErrorBoundary } from "../src/components/ErrorBoundary";

function Broken(): never {
  throw new Error("boom");
}

describe("error boundary (US10)", () => {
  it("shows a plain-English error page instead of a blank screen", () => {
    vi.spyOn(console, "error").mockImplementation(() => {}); // React logs the error too

    render(
      <ErrorBoundary>
        <Broken />
      </ErrorBoundary>,
    );

    expect(
      screen.getByRole("heading", {
        level: 1,
        name: "Sorry, there is a problem with the service",
      }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Go to change requests" })).toHaveAttribute(
      "href",
      "/requests",
    );
    expect(screen.queryByText("boom")).toBeNull(); // no internals shown
    expect(document.title).toBe(
      "Sorry, there is a problem with the service - Standard Change Register",
    );
  });

  it("renders the page normally when nothing goes wrong", () => {
    render(
      <ErrorBoundary>
        <p>All good</p>
      </ErrorBoundary>,
    );

    expect(screen.getByText("All good")).toBeInTheDocument();
  });
});
