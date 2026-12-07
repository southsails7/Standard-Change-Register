import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import type { AdminProduct, AdminStandardChange } from "../src/api/admin";
import { AppRoutes } from "../src/routes/AppRoutes";
import { ADMIN, REVIEWER, STANDARD_CHANGES } from "./fixtures";
import { ENGINEER, mockApi, type MockHandler } from "./mockApi";
import { renderWithProviders } from "./renderWithProviders";

const PRODUCTS: AdminProduct[] = [
  {
    id: 1,
    name: "Case Portal",
    description: "Caseworker app.",
    is_active: true,
    created_at: "2026-11-07T10:00:00Z",
  },
  {
    id: 2,
    name: "Platform",
    description: null,
    is_active: false,
    created_at: "2026-11-07T10:00:00Z",
  },
];
const ENTRIES: AdminStandardChange[] = [
  {
    id: 4,
    code: "SC-004",
    title: "Minor user interface change",
    description: "Small front-end change.",
    is_active: true,
    created_at: "2026-11-07T10:00:00Z",
  },
];

function asAdmin(routes: Record<string, MockHandler>, path: string) {
  const fetchSpy = mockApi({ "GET /api/auth/me": { body: ADMIN }, ...routes });
  renderWithProviders(<AppRoutes />, path);
  return fetchSpy;
}

function sentBody(fetchSpy: ReturnType<typeof mockApi>, method: string, url: string) {
  const call = fetchSpy.mock.calls.find(
    ([u, init]) => u === url && init?.method === method,
  );
  return call ? JSON.parse(String(call[1]?.body)) : undefined;
}

describe("admin products (US7)", () => {
  it("lists every product with its status", async () => {
    asAdmin(
      { "GET /api/admin/products": { body: { items: PRODUCTS } } },
      "/admin/products",
    );

    const table = await screen.findByRole("table", { name: "Products" });
    const rows = within(table).getAllByRole("row");
    expect(within(rows[1]!).getByText("Active")).toBeInTheDocument();
    expect(within(rows[2]!).getByText("Inactive")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Deactivate Case Portal" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Reactivate Platform" }),
    ).toBeInTheDocument();
    expect(document.title).toBe("Products - Standard Change Register");
  });

  it("adds a product and confirms it", async () => {
    const fetchSpy = asAdmin(
      {
        "GET /api/admin/products": { body: { items: PRODUCTS } },
        "POST /api/admin/products": {
          status: 201,
          body: { ...PRODUCTS[0], id: 3, name: "Payments", description: null },
        },
      },
      "/admin/products",
    );

    await userEvent.click(await screen.findByRole("button", { name: "Add a product" }));
    const dialog = screen.getByRole("dialog", { name: "Add a product" });
    await userEvent.type(within(dialog).getByLabelText(/^name/i), "Payments");
    await userEvent.click(within(dialog).getByRole("button", { name: "Save" }));

    expect(await screen.findByText("Payments was added.")).toBeInTheDocument();
    expect(sentBody(fetchSpy, "POST", "/api/admin/products")).toEqual({
      name: "Payments",
      description: null,
    });
  });

  it("checks the name before sending", async () => {
    const fetchSpy = asAdmin(
      { "GET /api/admin/products": { body: { items: PRODUCTS } } },
      "/admin/products",
    );

    await userEvent.click(await screen.findByRole("button", { name: "Add a product" }));
    await userEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(await screen.findByRole("link", { name: "Enter name" })).toHaveAttribute(
      "href",
      "#admin-name",
    );
    expect(sentBody(fetchSpy, "POST", "/api/admin/products")).toBeUndefined();
  });

  it("shows the server's message for a duplicate name", async () => {
    asAdmin(
      {
        "GET /api/admin/products": { body: { items: PRODUCTS } },
        "POST /api/admin/products": {
          status: 409,
          body: {
            error: {
              code: "CONFLICT",
              message: "A product called Case Portal already exists.",
            },
          },
        },
      },
      "/admin/products",
    );

    await userEvent.click(await screen.findByRole("button", { name: "Add a product" }));
    await userEvent.type(screen.getByLabelText(/^name/i), "case portal");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "A product called Case Portal already exists.",
    );
  });

  it("edits a product with its current values filled in", async () => {
    const fetchSpy = asAdmin(
      {
        "GET /api/admin/products": { body: { items: PRODUCTS } },
        "PATCH /api/admin/products/1": {
          body: { ...PRODUCTS[0], name: "Case Portal 2" },
        },
      },
      "/admin/products",
    );

    await userEvent.click(
      await screen.findByRole("button", { name: "Edit Case Portal" }),
    );
    const name = screen.getByLabelText(/^name/i);
    expect(name).toHaveValue("Case Portal");
    await userEvent.clear(name);
    await userEvent.type(name, "Case Portal 2");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(await screen.findByText("Case Portal 2 was updated.")).toBeInTheDocument();
    expect(sentBody(fetchSpy, "PATCH", "/api/admin/products/1")).toEqual({
      name: "Case Portal 2",
      description: "Caseworker app.",
    });
  });

  it("deactivates a product (soft delete)", async () => {
    const fetchSpy = asAdmin(
      {
        "GET /api/admin/products": { body: { items: PRODUCTS } },
        "PATCH /api/admin/products/1": { body: { ...PRODUCTS[0], is_active: false } },
      },
      "/admin/products",
    );

    await userEvent.click(
      await screen.findByRole("button", { name: "Deactivate Case Portal" }),
    );

    expect(await screen.findByText("Case Portal was deactivated.")).toBeInTheDocument();
    expect(sentBody(fetchSpy, "PATCH", "/api/admin/products/1")).toEqual({
      is_active: false,
    });
  });

  it("is only for admins", async () => {
    mockApi({ "GET /api/auth/me": { body: REVIEWER } });

    renderWithProviders(<AppRoutes />, "/admin/products");

    expect(
      await screen.findByRole("heading", {
        name: "You do not have permission to view this page",
      }),
    ).toBeInTheDocument();
  });
});

describe("admin catalogue (US7)", () => {
  it("adds an entry without choosing a code", async () => {
    const fetchSpy = asAdmin(
      {
        "GET /api/admin/standard-changes": { body: { items: ENTRIES } },
        "POST /api/admin/standard-changes": {
          status: 201,
          body: { ...ENTRIES[0], id: 8, code: "SC-008", title: "Log level change" },
        },
      },
      "/admin/catalogue",
    );

    await userEvent.click(
      await screen.findByRole("button", { name: "Add a standard change" }),
    );
    await userEvent.type(screen.getByLabelText(/^title/i), "Log level change");
    await userEvent.type(
      screen.getByLabelText(/^description/i),
      "Raise or lower a log level.",
    );
    await userEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(await screen.findByText("SC-008 was added.")).toBeInTheDocument();
    expect(sentBody(fetchSpy, "POST", "/api/admin/standard-changes")).toEqual({
      title: "Log level change",
      description: "Raise or lower a log level.",
    });
  });

  it("requires a description of at least 10 characters", async () => {
    asAdmin(
      { "GET /api/admin/standard-changes": { body: { items: ENTRIES } } },
      "/admin/catalogue",
    );

    await userEvent.click(
      await screen.findByRole("button", { name: "Add a standard change" }),
    );
    await userEvent.type(screen.getByLabelText(/^title/i), "Log level change");
    await userEvent.type(screen.getByLabelText(/^description/i), "Short");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(
      await screen.findByRole("link", {
        name: "Description must be at least 10 characters",
      }),
    ).toBeInTheDocument();
  });
});

describe("read-only catalogue (section 17, row 1)", () => {
  it("shows engineers the active catalogue", async () => {
    mockApi({
      "GET /api/auth/me": { body: ENGINEER },
      "GET /api/standard-changes": { body: { items: STANDARD_CHANGES } },
    });

    renderWithProviders(<AppRoutes />, "/catalogue");

    const table = await screen.findByRole("table", { name: "Standard change catalogue" });
    expect(within(table).getByText("SC-004")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /add/i })).toBeNull();
  });

  it("gives admins their links in the navigation drawer", async () => {
    asAdmin(
      { "GET /api/admin/products": { body: { items: PRODUCTS } } },
      "/admin/products",
    );

    const nav = await screen.findByRole("navigation", { name: "Main" });
    expect(
      within(nav)
        .getAllByRole("link")
        .map((link) => link.textContent),
    ).toEqual([
      "All change requests",
      "Products",
      "Standard change catalogue",
      "Audit log",
    ]);
  });
});
