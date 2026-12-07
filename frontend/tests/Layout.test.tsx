import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "../src/routes/AppRoutes";
import { COLOR_MODE_STORAGE_KEY } from "../src/theme/colorMode";
import { ADMIN, CATALOGUE_ROUTES, pageOf, REVIEWER } from "./fixtures";
import { ENGINEER, mockApi } from "./mockApi";
import { renderWithProviders } from "./renderWithProviders";

const COUNTS = {
  body: {
    counts: {
      draft: 0,
      auto_approved: 0,
      pending_review: 0,
      approved: 0,
      rejected: 0,
      implemented: 0,
    },
    total: 0,
  },
};

function openAs(user: unknown, path = "/requests") {
  mockApi({
    "GET /api/auth/me": { body: user },
    "GET /api/change-requests?page=1&page_size=20": { body: pageOf([]) },
    "GET /api/dashboard/counts": COUNTS,
    "GET /api/reviews/queue?page=1&page_size=20": { body: pageOf([]) },
    ...CATALOGUE_ROUTES,
  });
  renderWithProviders(<AppRoutes />, path);
}

/** The Menu button (display:none in jsdom, so its name is not computed). */
function menuButton(): HTMLElement {
  const button = document.querySelector<HTMLElement>(
    '[aria-controls="mobile-navigation"]',
  );
  expect(button).toHaveTextContent("Menu");
  return button!;
}

async function navLinks() {
  const nav = await screen.findByRole("navigation", { name: "Main" });
  return within(nav).getAllByRole("link");
}

describe("navigation drawer (wireframes 2-5)", () => {
  it.each([
    [ENGINEER, ["My change requests", "Raise a change", "Standard change catalogue"]],
    [
      REVIEWER,
      [
        "Review queue",
        "All change requests",
        "Raise a change",
        "Standard change catalogue",
      ],
    ],
    [
      ADMIN,
      ["All change requests", "Products", "Standard change catalogue", "Audit log"],
    ],
  ])("shows only the pages the role can use", async (user, labels) => {
    openAs(user);

    expect((await navLinks()).map((link) => link.textContent)).toEqual(labels);
  });

  it("marks the current page", async () => {
    openAs(ENGINEER);

    const links = await navLinks();
    expect(links[0]).toHaveAttribute("aria-current", "page");
    expect(links[1]).not.toHaveAttribute("aria-current");
  });

  it("opens the menu on small screens and closes it after choosing a page", async () => {
    // jsdom applies the CSS media queries at a fixed 1024px width, where the
    // Menu button and drawer are display:none, so query hidden elements. The
    // 320px behaviour is checked in a real browser (axe and screenshots).
    openAs(ENGINEER);

    await screen.findByRole("navigation", { name: "Main" });
    const menu = menuButton();
    expect(menu).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(menu);
    const drawer = await screen.findByRole("presentation", { hidden: true });
    await userEvent.click(
      within(drawer).getByRole("link", {
        name: "Standard change catalogue",
        hidden: true,
      }),
    );

    expect(
      await screen.findByRole("heading", { level: 1, name: "Standard change catalogue" }),
    ).toBeInTheDocument();
    expect(menuButton()).toHaveAttribute("aria-expanded", "false");
  });

  it("has no drawer or menu when signed out", async () => {
    mockApi({
      "GET /api/auth/me": {
        status: 401,
        body: { error: { code: "UNAUTHENTICATED", message: "Sign in." } },
      },
    });

    renderWithProviders(<AppRoutes />, "/login");

    expect(await screen.findByRole("heading", { name: /sign in/i })).toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Main" })).toBeNull();
    expect(document.querySelector('[aria-controls="mobile-navigation"]')).toBeNull();
  });
});

describe("dark mode", () => {
  it("is a toggle button that switches the theme and is remembered", async () => {
    openAs(ENGINEER);

    const toggle = await screen.findByRole("button", { name: "Dark mode" });
    expect(toggle).toHaveAttribute("aria-pressed", "false");
    await userEvent.click(toggle);

    expect(toggle).toHaveAttribute("aria-pressed", "true");
    expect(window.localStorage.getItem(COLOR_MODE_STORAGE_KEY)).toBe("dark");
    expect(getComputedStyle(document.body).backgroundColor).toBe("rgb(18, 18, 18)");
  });

  it("starts in the mode chosen on an earlier visit", async () => {
    window.localStorage.setItem(COLOR_MODE_STORAGE_KEY, "dark");

    openAs(ENGINEER);

    expect(await screen.findByRole("button", { name: "Dark mode" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("is available before signing in", async () => {
    mockApi({
      "GET /api/auth/me": {
        status: 401,
        body: { error: { code: "UNAUTHENTICATED", message: "Sign in." } },
      },
    });

    renderWithProviders(<AppRoutes />, "/login");

    expect(await screen.findByRole("button", { name: "Dark mode" })).toBeInTheDocument();
  });
});

describe("accessibility statement", () => {
  it("is open to everyone and linked from every page's footer", async () => {
    mockApi({
      "GET /api/auth/me": {
        status: 401,
        body: { error: { code: "UNAUTHENTICATED", message: "Sign in." } },
      },
    });

    renderWithProviders(<AppRoutes />, "/login");
    await userEvent.click(
      await screen.findByRole("link", { name: "Accessibility statement" }),
    );

    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: "Accessibility statement for the Standard Change Register",
      }),
    ).toBeInTheDocument();
    expect(document.title).toBe("Accessibility statement - Standard Change Register");
  });

  it("follows the GOV.UK sample structure", async () => {
    mockApi({ "GET /api/auth/me": { body: ENGINEER } });

    renderWithProviders(<AppRoutes />, "/accessibility");

    await screen.findByRole("heading", { level: 1 });
    expect(
      screen.getAllByRole("heading", { level: 2 }).map((h) => h.textContent),
    ).toEqual([
      "How accessible this website is",
      "Feedback and contact information",
      "Reporting accessibility problems with this website",
      "Enforcement procedure",
      "Technical information about this website’s accessibility",
      "What we’re doing to improve accessibility",
      "Preparation of this accessibility statement",
    ]);
    expect(
      screen.getByRole("link", { name: /Equality Advisory and Support Service/ }),
    ).toHaveAttribute("href", "https://www.equalityadvisoryservice.com/");
    expect(screen.queryByText(/draft/i)).toBeNull();
  });
});
