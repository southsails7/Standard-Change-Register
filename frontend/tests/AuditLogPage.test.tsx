import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import type { AuditEntry } from "../src/api/audit";
import { AppRoutes } from "../src/routes/AppRoutes";
import { ADMIN, pageOf } from "./fixtures";
import { ENGINEER, mockApi, type MockHandler } from "./mockApi";
import { renderWithProviders } from "./renderWithProviders";

const ENTRY: AuditEntry = {
  id: 40,
  created_at: "2026-12-02T10:00:00Z",
  action: "CR_REJECTED",
  user: { id: 2, name: "Bob W" },
  change_request: { id: 8, reference: "CR-0008" },
  details: { reference: "CR-0008", comment: "Conflicts with the session policy." },
};
const FIRST_PAGE = "GET /api/audit?page=1&page_size=25";

function openAudit(routes: Record<string, MockHandler> = {}, path = "/admin/audit") {
  const fetchSpy = mockApi({
    "GET /api/auth/me": { body: ADMIN },
    [FIRST_PAGE]: { body: { ...pageOf([]), items: [ENTRY], total: 1, page_size: 25 } },
    ...routes,
  });
  renderWithProviders(<AppRoutes />, path);
  return fetchSpy;
}

describe("audit log (US9)", () => {
  it("lists entries with who, what, which request and the details", async () => {
    openAudit();

    const table = await screen.findByRole("table", { name: /audit log entries/i });
    const row = within(table).getAllByRole("row")[1]!;
    expect(within(row).getByText("2 Dec 2026, 10:00")).toBeInTheDocument();
    expect(within(row).getByText("Bob W")).toBeInTheDocument();
    expect(within(row).getByText("CR_REJECTED")).toBeInTheDocument();
    expect(within(row).getByRole("link", { name: "CR-0008" })).toHaveAttribute(
      "href",
      "/requests/8",
    );
    expect(
      within(row).getByText(
        "reference: CR-0008 · comment: Conflicts with the session policy.",
      ),
    ).toBeInTheDocument();
    expect(document.title).toBe("Audit log - Standard Change Register");
  });

  it("filters by text and action, and the CSV link uses the same filters", async () => {
    const filtered = "GET /api/audit?q=bob&action=CR_REJECTED&page=1&page_size=25";
    openAudit({ [filtered]: { body: { ...pageOf([]), page_size: 25 } } });

    const search = await screen.findByRole("search", { name: "Filter the audit log" });
    expect(within(search).queryByRole("button", { name: "Clear filters" })).toBeNull();
    await userEvent.type(within(search).getByLabelText("Search"), "bob");
    await userEvent.selectOptions(within(search).getByLabelText("Action"), "CR_REJECTED");
    await userEvent.click(within(search).getByRole("button", { name: "Apply filters" }));

    expect(await screen.findByText("0 entries")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Clear filters" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Download CSV" })).toHaveAttribute(
      "href",
      "/api/audit/export.csv?q=bob&action=CR_REJECTED",
    );
  });

  it("checks the date range is in order", async () => {
    openAudit();
    const search = await screen.findByRole("search");

    await userEvent.type(within(search).getByLabelText("From"), "2026-12-10");
    await userEvent.type(within(search).getByLabelText("To"), "2026-12-01");
    await userEvent.click(within(search).getByRole("button", { name: "Apply filters" }));

    expect(
      await screen.findByText("To must be the same as or after from"),
    ).toBeInTheDocument();
  });

  it("is only for admins", async () => {
    mockApi({ "GET /api/auth/me": { body: ENGINEER } });

    renderWithProviders(<AppRoutes />, "/admin/audit");

    expect(
      await screen.findByRole("heading", {
        name: "You do not have permission to view this page",
      }),
    ).toBeInTheDocument();
  });
});
