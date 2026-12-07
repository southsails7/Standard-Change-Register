import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "../src/routes/AppRoutes";
import { CATALOGUE_ROUTES, makeChange, pageOf, REVIEWER } from "./fixtures";
import { mockApi, type MockHandler } from "./mockApi";
import { renderWithProviders } from "./renderWithProviders";

const COUNTS = {
  body: {
    counts: {
      draft: 1,
      auto_approved: 2,
      pending_review: 4,
      approved: 2,
      rejected: 2,
      implemented: 2,
    },
    total: 13,
  },
};
const FIRST_PAGE = "GET /api/change-requests?page=1&page_size=20";

function openDashboard(routes: Record<string, MockHandler> = {}, path = "/requests") {
  const fetchSpy = mockApi({
    "GET /api/auth/me": { body: REVIEWER },
    "GET /api/dashboard/counts": COUNTS,
    [FIRST_PAGE]: { body: pageOf([makeChange()]) },
    ...CATALOGUE_ROUTES,
    ...routes,
  });
  renderWithProviders(<AppRoutes />, path);
  return fetchSpy;
}

function requestedUrls(fetchSpy: ReturnType<typeof mockApi>): string[] {
  return fetchSpy.mock.calls.map(([url]) => String(url));
}

describe("dashboard cards (US4)", () => {
  it("shows the four agreed status counts, each linking to a filtered list", async () => {
    openDashboard();

    const cards = await screen.findByRole("list", { name: "Requests by status" });
    const links = within(cards).getAllByRole("link");
    expect(links.map((link) => link.textContent)).toEqual([
      "2Auto-approved",
      "4Pending review",
      "2Approved",
      "2Rejected",
    ]);
    expect(links[1]).toHaveAttribute("href", "/requests?status=pending_review");
  });
});

describe("filters (US8)", () => {
  it("applies filters, puts them in the URL and asks the server for them", async () => {
    const filtered =
      "GET /api/change-requests?page=1&page_size=20&q=replica&status=approved&product_id=1";
    const fetchSpy = openDashboard({
      [filtered]: { body: pageOf([makeChange({ reference: "CR-0005" })]) },
    });

    const search = await screen.findByRole("search", { name: "Filter change requests" });
    await userEvent.type(within(search).getByLabelText("Search"), "replica");
    await userEvent.selectOptions(within(search).getByLabelText("Status"), "Approved");
    await userEvent.selectOptions(
      within(search).getByLabelText("Product"),
      "Case Portal",
    );
    await userEvent.click(within(search).getByRole("button", { name: "Apply filters" }));

    expect(
      await screen.findByText("1 change request match the filters"),
    ).toBeInTheDocument();
    expect(requestedUrls(fetchSpy)).toContain(filtered.slice(4));
  });

  it("reads filters from the URL, so links and Back keep them", async () => {
    const url = "GET /api/change-requests?page=1&page_size=20&status=pending_review";
    openDashboard({ [url]: { body: pageOf([]) } }, "/requests?status=pending_review");

    expect(
      await screen.findByText(
        "No change requests match the filters. Try changing or clearing them.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Status")).toHaveValue("pending_review");
    expect(screen.getByRole("button", { name: "Clear filters" })).toBeInTheDocument();
  });

  it("checks that the date range is in order before searching", async () => {
    const fetchSpy = openDashboard();
    const search = await screen.findByRole("search");

    await userEvent.type(within(search).getByLabelText("Planned from"), "2026-12-20");
    await userEvent.type(within(search).getByLabelText("Planned to"), "2026-12-10");
    await userEvent.click(within(search).getByRole("button", { name: "Apply filters" }));

    expect(
      await screen.findByText("Planned to must be the same as or after planned from"),
    ).toBeInTheDocument();
    expect(requestedUrls(fetchSpy).some((url) => url.includes("planned_from"))).toBe(
      false,
    );
  });

  it("clears the filters", async () => {
    const url = "GET /api/change-requests?page=1&page_size=20&q=port";
    openDashboard({ [url]: { body: pageOf([]) } }, "/requests?q=port");

    await userEvent.click(await screen.findByRole("button", { name: "Clear filters" }));

    expect(await screen.findByText("1 change request")).toBeInTheDocument();
    expect(screen.getByLabelText("Search")).toHaveValue("");
  });
});
