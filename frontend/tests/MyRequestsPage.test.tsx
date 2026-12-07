import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "../src/routes/AppRoutes";
import { ADMIN, makeChange, pageOf, REVIEWER } from "./fixtures";
import { EMPTY_LIST, ENGINEER, mockApi } from "./mockApi";
import { renderWithProviders } from "./renderWithProviders";

const FIRST_PAGE = "GET /api/change-requests?page=1&page_size=20";

describe("my change requests (US4)", () => {
  it("lists the engineer's requests with status chips and links", async () => {
    mockApi({
      "GET /api/auth/me": { body: ENGINEER },
      [FIRST_PAGE]: {
        body: pageOf([
          makeChange({ status: "auto_approved", planned_date: "2026-12-20" }),
          makeChange({ id: 12, reference: "CR-0012", status: "pending_review" }),
        ]),
      },
    });

    renderWithProviders(<AppRoutes />, "/requests");

    const table = await screen.findByRole("table", { name: "My change requests" });
    const rows = within(table).getAllByRole("row");
    expect(rows).toHaveLength(3); // header + 2
    expect(within(rows[1]!).getByRole("link", { name: "CR-0013" })).toHaveAttribute(
      "href",
      "/requests/13",
    );
    expect(within(rows[1]!).getByText("Auto-approved")).toBeInTheDocument();
    expect(within(rows[1]!).getByText("20 Dec 2026")).toBeInTheDocument();
    expect(within(rows[2]!).getByText("Pending review")).toBeInTheDocument();
    expect(screen.queryByRole("columnheader", { name: "Raised by" })).toBeNull();
    expect(
      within(screen.getByRole("main")).getByRole("link", { name: "Raise a change" }),
    ).toHaveAttribute("href", "/requests/new");
    expect(document.title).toBe("My change requests - Standard Change Register");
  });

  it("explains when there are no requests yet", async () => {
    mockApi({ "GET /api/auth/me": { body: ENGINEER }, ...EMPTY_LIST });

    renderWithProviders(<AppRoutes />, "/requests");

    expect(
      await screen.findByText("You have not raised any change requests yet."),
    ).toBeInTheDocument();
  });

  it("shows reviewers everyone's requests; reviewers can raise one too", async () => {
    mockApi({
      "GET /api/auth/me": { body: REVIEWER },
      [FIRST_PAGE]: { body: pageOf([makeChange()]) },
    });

    renderWithProviders(<AppRoutes />, "/requests");

    expect(
      await screen.findByRole("heading", { level: 1, name: "All change requests" }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole("columnheader", { name: "Raised by" }),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("main")).getByRole("link", { name: "Raise a change" }),
    ).toBeInTheDocument();
  });

  it("does not offer admins a Raise button", async () => {
    mockApi({
      "GET /api/auth/me": { body: ADMIN },
      [FIRST_PAGE]: { body: pageOf([makeChange()]) },
    });

    renderWithProviders(<AppRoutes />, "/requests");

    expect(
      await screen.findByRole("heading", { level: 1, name: "All change requests" }),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("main")).queryByRole("link", { name: "Raise a change" }),
    ).toBeNull();
  });

  it("moves to the next page", async () => {
    const items = [makeChange()];
    mockApi({
      "GET /api/auth/me": { body: ENGINEER },
      [FIRST_PAGE]: { body: pageOf(items, { total: 25, pages: 2 }) },
      "GET /api/change-requests?page=2&page_size=20": {
        body: pageOf([makeChange({ id: 1, reference: "CR-0001" })], {
          total: 25,
          page: 2,
          pages: 2,
        }),
      },
    });
    renderWithProviders(<AppRoutes />, "/requests");

    await userEvent.click(await screen.findByRole("button", { name: /next page/i }));

    expect(await screen.findByRole("link", { name: "CR-0001" })).toBeInTheDocument();
  });

  it("shows the server's message if the list cannot be loaded", async () => {
    mockApi({
      "GET /api/auth/me": { body: ENGINEER },
      [FIRST_PAGE]: {
        status: 500,
        body: { error: { code: "INTERNAL_ERROR", message: "Something went wrong" } },
      },
    });

    renderWithProviders(<AppRoutes />, "/requests");

    expect(await screen.findByRole("alert")).toHaveTextContent("Something went wrong");
  });
});
