// Accessibility (section 13, D44): axe-core with the WCAG 2.0-2.2 A and AA
// tags on every route, as each role, in light and dark mode, at desktop width
// and at 320px (where the page itself must not scroll sideways, WCAG 1.4.10).
// Error and dialog states are checked too. Any violation fails CI.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

import { ACCOUNTS, signIn } from "./support.mjs";

const TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const VIEWPORTS = {
  desktop: { width: 1280, height: 800 },
  "320px": { width: 320, height: 640 },
};

/** Routes per role. "action" reaches an extra state to check after the page. */
const ROUTES = {
  "signed out": {
    account: null,
    pages: [
      {
        url: "/login",
        action: async (page) =>
          page.getByRole("button", { name: "Sign in" }).click(),
        state: "sign-in errors",
      },
      { url: "/accessibility" },
      { url: "/no-such-page" },
    ],
  },
  engineer: {
    account: ACCOUNTS.alice,
    pages: [
      { url: "/requests" },
      { url: "/requests?status=pending_review" },
      {
        url: "/requests/new",
        action: async (page) =>
          page.getByRole("button", { name: "Submit" }).click(),
        state: "form errors",
      },
      { url: "/requests/12" },
      { url: "/requests/12/edit" },
      { url: "/catalogue" },
    ],
  },
  reviewer: {
    account: ACCOUNTS.bob,
    pages: [
      { url: "/review" },
      {
        url: "/review?id=9",
        action: async (page) => {
          await page.getByRole("radio", { name: "Reject" }).check();
          await page.getByRole("button", { name: "Record decision" }).click();
        },
        state: "reject without a comment",
      },
      { url: "/requests" },
      { url: "/catalogue" },
    ],
  },
  admin: {
    account: ACCOUNTS.eve,
    pages: [
      { url: "/requests" },
      {
        url: "/admin/products",
        action: async (page) => {
          await page.getByRole("button", { name: "Add a product" }).click();
          await page
            .getByRole("dialog")
            .getByRole("button", { name: "Save" })
            .click();
        },
        state: "add dialog with errors",
      },
      { url: "/admin/catalogue" },
      { url: "/admin/audit" },
      { url: "/review" }, // the "no permission" page
    ],
  },
};

/** Problems on the page as it is now, as readable lines. */
async function problems(page, where) {
  const found = [];
  const result = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  for (const violation of result.violations) {
    const targets = violation.nodes
      .slice(0, 3)
      .map((node) => node.target.join(" "))
      .join(", ");
    found.push(
      `${where}: ${violation.id} (${violation.impact}) ${violation.help} [${targets}]`,
    );
  }
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  if (overflow > 1)
    found.push(`${where}: the page scrolls sideways by ${overflow}px`);
  return found;
}

for (const [role, { account, pages }] of Object.entries(ROUTES)) {
  for (const colorScheme of ["light", "dark"]) {
    for (const [width, viewport] of Object.entries(VIEWPORTS)) {
      test(`${role}, ${colorScheme} mode, ${width}: no WCAG 2.2 AA violations`, async ({
        browser,
      }) => {
        const context = await browser.newContext({ colorScheme, viewport });
        const page = await context.newPage();
        if (account) await signIn(page, account);
        const found = [];
        for (const { url, action, state } of pages) {
          await page.goto(url);
          await page.getByRole("heading", { level: 1 }).first().waitFor();
          await page.waitForLoadState("networkidle");
          found.push(...(await problems(page, url)));
          if (action) {
            await action(page);
            await page.waitForTimeout(800); // let dialogs and messages finish appearing
            found.push(...(await problems(page, `${url} (${state})`)));
          }
        }
        await context.close();
        expect(found, found.join("\n")).toEqual([]);
      });
    }
  }
}
