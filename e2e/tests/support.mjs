// Shared helpers for the end-to-end tests.
import { expect } from "@playwright/test";

/** Demo accounts. Passwords come from the environment in CI (the container
 *  is started with random ones); locally they default to the development
 *  passwords in the README. */
export const ACCOUNTS = {
  alice: {
    name: "Alice W",
    email: "alice.w@standardchangeregister.com",
    password: process.env.E2E_ENGINEER_PASSWORD ?? "Engineer-demo-1",
  },
  bob: {
    name: "Bob W",
    email: "bob.w@standardchangeregister.com",
    password: process.env.E2E_REVIEWER_PASSWORD ?? "Reviewer-demo-1",
  },
  charlie: {
    name: "Charlie W",
    email: "charlie.w@standardchangeregister.com",
    password: process.env.E2E_REVIEWER2_PASSWORD ?? "Reviewer-demo-2",
  },
  eve: {
    name: "Eve W",
    email: "eve.w@standardchangeregister.com",
    password: process.env.E2E_ADMIN_PASSWORD ?? "Admin-demo-1",
  },
};

export async function signIn(page, account) {
  await page.goto("/login");
  await page.getByLabel("Email address").fill(account.email);
  await page.getByLabel("Password").fill(account.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
}

/** A new browser context (its own cookies) signed in as `account`. */
export async function pageAs(browser, account, options = {}) {
  const context = await browser.newContext(options);
  const page = await context.newPage();
  await signIn(page, account);
  return page;
}

/** YYYY-MM-DD `days` after today in London (the app's business date). */
export function daysFromToday(days) {
  const today = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Europe/London",
  }).format(new Date());
  const date = new Date(`${today}T12:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

/** A title no other test run has used, so reruns never collide. */
export function uniqueTitle(prefix) {
  return `${prefix} ${Date.now().toString(36)}`;
}

/**
 * Raises and submits a change through the form. `type` is the radio label
 * (e.g. "SC-004 Minor user interface change", or "Something else ...").
 * Returns the new request's id and reference.
 */
export async function raiseChange(
  page,
  { title, type, product = "Case Portal" },
) {
  await page.goto("/requests/new");
  await page.getByLabel("Product").selectOption({ label: product });
  await page.getByLabel("Planned date").fill(daysFromToday(7));
  await page.getByLabel("Title").fill(title);
  await page
    .getByLabel("Description")
    .fill("Created by the end-to-end tests. Front end only, no data change.");
  await page.getByLabel(type).check();
  await page.getByRole("button", { name: "Submit" }).click();
  await page.waitForURL(/\/requests\/\d+$/);
  const id = Number(new URL(page.url()).pathname.split("/").pop());
  const heading = page.getByRole("heading", { level: 1 });
  await expect(heading).toHaveText(/^CR-\d{4}: /); // the request page has loaded
  const reference = (await heading.textContent()).match(/CR-\d{4}/)[0];
  return { id, reference };
}

export const SOMETHING_ELSE = "Something else (needs a security review)";
