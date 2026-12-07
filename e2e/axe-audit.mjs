// Accessibility audit: runs axe-core on every page, as each role, in light
// and dark mode, at desktop and 320 px widths, and lists any WCAG 2.2 AA
// violations. Phase 7 turns this into Playwright tests that gate CI.
//
// Usage:  node axe-audit.mjs <base-url>
//   e.g.  node axe-audit.mjs http://localhost:8106
// Run against a fresh container started with FLASK_ENV=development.
import AxeBuilder from "@axe-core/playwright";
import { chromium } from "@playwright/test";

const TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const ACCOUNTS = {
  engineer: {
    email: "alice.w@standardchangeregister.com",
    password: "Engineer-demo-1",
  },
  reviewer: {
    email: "bob.w@standardchangeregister.com",
    password: "Reviewer-demo-1",
  },
  admin: {
    email: "eve.w@standardchangeregister.com",
    password: "Admin-demo-1",
  },
};
const PAGES = {
  anonymous: ["/login", "/accessibility", "/no-such-page"],
  engineer: [
    "/requests",
    "/requests?status=pending_review",
    "/requests/new",
    "/requests/12",
    "/requests/12/edit",
    "/catalogue",
    "/accessibility",
  ],
  reviewer: ["/review", "/review?id=9", "/requests", "/catalogue"],
  admin: [
    "/requests",
    "/admin/products",
    "/admin/catalogue",
    "/admin/audit",
    "/review",
  ],
};
const VIEWPORTS = {
  desktop: { width: 1280, height: 800 },
  narrow: { width: 320, height: 640 },
};

const baseURL = process.argv[2];
if (!baseURL) {
  console.error("Usage: node axe-audit.mjs <base-url>");
  process.exit(2);
}

async function signIn(page, account) {
  await page.goto("/login");
  await page.getByLabel("Email address").fill(account.email);
  await page.getByLabel("Password").fill(account.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByRole("button", { name: "Sign out" }).waitFor();
}

/** Extra states that only appear after an action (dialogs, errors). Returns
 *  a label for the state reached, or null when there is none. */
async function interaction(page, role, url) {
  if (url === "/login") {
    await page.getByRole("button", { name: "Sign in" }).click();
    return "sign-in errors";
  }
  if (url === "/requests/new") {
    await page.getByRole("button", { name: "Submit" }).click();
    return "raise errors";
  }
  if (role === "admin" && url === "/admin/products") {
    await page.getByRole("button", { name: "Add a product" }).click();
    await page
      .getByRole("dialog")
      .getByRole("button", { name: "Save" })
      .click();
    return "add dialog with errors";
  }
  if (url === "/review?id=9" && role === "reviewer") {
    await page.getByRole("radio", { name: "Reject" }).click();
    await page.getByRole("button", { name: "Record decision" }).click();
    return "reject without a comment";
  }
  return null;
}

let failures = 0;
let checks = 0;

/** Runs axe and the 320px overflow check on the page as it is now. */
async function audit(page, where) {
  const result = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  checks += 1;
  // Reflow: the page itself must not scroll sideways (tables scroll inside
  // their own container, which WCAG 1.4.10 allows).
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  if (overflow > 1) {
    failures += 1;
    console.log(`FAIL ${where}: page scrolls sideways by ${overflow}px`);
  }
  for (const violation of result.violations) {
    failures += 1;
    console.log(
      `FAIL ${where}: ${violation.id} (${violation.impact}) ${violation.help}`,
    );
    for (const node of violation.nodes.slice(0, 3)) {
      console.log(
        `     ${node.target.join(" ")} :: ${node.failureSummary?.split("\n")[1]?.trim() ?? ""}`,
      );
    }
  }
}

const browser = await chromium.launch({ channel: "chrome" });
for (const [role, urls] of Object.entries(PAGES)) {
  for (const [scheme, viewportName] of [
    ["light", "desktop"],
    ["dark", "desktop"],
    ["light", "narrow"],
    ["dark", "narrow"],
  ]) {
    const context = await browser.newContext({
      baseURL,
      colorScheme: scheme,
      viewport: VIEWPORTS[viewportName],
    });
    const page = await context.newPage();
    if (ACCOUNTS[role]) await signIn(page, ACCOUNTS[role]);
    for (const url of urls) {
      await page.goto(url);
      await page.getByRole("heading", { level: 1 }).first().waitFor();
      await page.waitForLoadState("networkidle");
      await audit(page, `${role} ${scheme} ${viewportName} ${url}`);
      const state = await interaction(page, role, url);
      if (state) {
        await page.waitForTimeout(800); // let dialogs and messages finish appearing
        await audit(
          page,
          `${role} ${scheme} ${viewportName} ${url} (${state})`,
        );
      }
    }
    await context.close();
  }
}
await browser.close();
console.log(`${checks} page states checked, ${failures} problem(s).`);
process.exit(failures ? 1 : 0);
