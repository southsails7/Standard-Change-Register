// Captures UI screenshots for the milestone documents.
//
// Usage:  node capture-screenshots.mjs <phase> <base-url>
//   e.g.  node capture-screenshots.mjs phase-3 http://localhost:8000
//
// Screenshots are written to ../milestones/screenshots/<phase>/. Each phase
// has its own flow because the UI changed. Run each against that phase's build
// (phase-1 = tag 0.0.1, phase-2 = tag 0.0.2), in a
// container started with FLASK_ENV=development, so the seeded demo accounts
// have their documented development passwords.
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

import { chromium } from "@playwright/test";

const ALICE = {
  email: "alice.w@standardchangeregister.com",
  password: "Engineer-demo-1",
};
const BOB = {
  email: "bob.w@standardchangeregister.com",
  password: "Reviewer-demo-1",
};
const CHARLIE = {
  email: "charlie.w@standardchangeregister.com",
  password: "Reviewer-demo-2",
};
const EVE = {
  email: "eve.w@standardchangeregister.com",
  password: "Admin-demo-1",
};
const DESKTOP = { width: 1280, height: 800 };
const MOBILE = { width: 320, height: 640 }; // WCAG 1.4.10 reflow width

const here = path.dirname(fileURLToPath(import.meta.url));

/** YYYY-MM-DD `days` after today in London (the app's business date). */
function daysFromToday(days) {
  const today = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Europe/London",
  }).format(new Date());
  const date = new Date(`${today}T12:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

/** Saves a full-page screenshot as NN-name.png. */
function shooter(page, outDir) {
  let count = 0;
  return async (name) => {
    count += 1;
    const file = path.join(
      outDir,
      `${String(count).padStart(2, "0")}-${name}.png`,
    );
    await page.waitForLoadState("networkidle");
    await page.waitForTimeout(600); // let MUI transitions (e.g. toasts) finish
    await page.screenshot({ path: file, fullPage: true });
    console.log(`  saved ${path.relative(path.join(here, ".."), file)}`);
  };
}

async function signIn(page, account) {
  await page.goto("/login");
  await page.getByLabel("Email address").fill(account.email);
  await page.getByLabel("Password").fill(account.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByRole("button", { name: "Sign out" }).waitFor();
}

async function signOut(page) {
  await page.getByRole("button", { name: "Sign out" }).click();
  await page.getByRole("heading", { level: 1, name: "Sign in" }).waitFor();
}

/** Phase 1 (0.0.1): hello world page and the custom 404. */
async function release001(page, shot) {
  await page.goto("/");
  await page.getByRole("heading", { level: 1 }).waitFor();
  await page.waitForTimeout(500); // let the health check result render
  await shot("hello-world-health-check");
  await page.goto("/no-such-page");
  await page.getByRole("heading", { name: "Page not found" }).waitFor();
  await shot("page-not-found");
}

/** Phase 2 (0.0.2): sign in, validation, generic error, signed-in shell. */
async function release002(page, shot) {
  await page.goto("/");
  await page.getByRole("heading", { level: 1, name: "Sign in" }).waitFor();
  await shot("sign-in");

  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByText("There is a problem").waitFor();
  await shot("sign-in-error-summary");

  await page.getByLabel("Email address").fill(ALICE.email);
  await page.getByLabel("Password").fill("not-the-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByText("Email address or password is incorrect.").waitFor();
  await shot("sign-in-wrong-details");

  await page.getByLabel("Password").fill(ALICE.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByText("You are signed in as Alice W.").waitFor();
  await shot("signed-in-home");

  await signOut(page);
  await page.getByText("You have signed out.").waitFor();
  await shot("signed-out-confirmation");

  await page.setViewportSize(MOBILE);
  await page.reload();
  await page.getByRole("heading", { level: 1, name: "Sign in" }).waitFor();
  await shot("sign-in-320px");
}

/** Phase 3: change request list, raise/submit, detail, edit, reviewer view. */
async function release003(page, shot) {
  await signIn(page, ALICE);
  await page.goto("/requests");
  await page.getByRole("table", { name: "My change requests" }).waitFor();
  await shot("my-change-requests");

  await page.goto("/requests/new");
  await page.getByRole("button", { name: "Save draft" }).click();
  await page.getByText("There is a problem").waitFor();
  await shot("raise-a-change-error-summary");

  await page.getByLabel("Product").selectOption({ label: "Case Portal" });
  await page.getByLabel("Planned date").fill(daysFromToday(7));
  await page.getByLabel("Title").fill("Add reset button to the appeal form");
  await page
    .getByLabel("Description")
    .fill(
      "Adds a Reset form button to the appeal form. Front end only, no data change.",
    );
  await page.getByLabel("SC-004 Minor user interface change").check();
  await page.getByText("so it will be auto-approved").waitFor();
  await shot("raise-a-change-will-be-auto-approved");

  await page.getByLabel("Something else (needs a security review)").check();
  await page.getByText("sent to a security reviewer when you submit").waitFor();
  await shot("raise-a-change-will-be-reviewed");

  await page.getByLabel("SC-004 Minor user interface change").check();
  await page.getByRole("button", { name: "Submit" }).click();
  await page.getByText("and was auto-approved.").waitFor();
  await shot("submitted-and-auto-approved");

  // Open a seeded rejected request: the reviewer's comment and Edit button.
  const list = await (
    await page.request.get("/api/change-requests?page_size=100")
  ).json();
  const rejected = list.items.find((item) => item.status === "rejected");
  await page.goto(`/requests/${rejected.id}`);
  await page.getByRole("heading", { name: "Security review" }).waitFor();
  await shot("rejected-request-with-review");

  await page.goto(`/requests/${rejected.id}/edit`);
  await page.getByText("returns this request to draft").waitFor();
  await shot("edit-rejected-request");

  await page.setViewportSize(MOBILE);
  await page.goto("/requests");
  await page.getByRole("table", { name: "My change requests" }).waitFor();
  await shot("my-change-requests-320px");
  await page.setViewportSize(DESKTOP);

  await signOut(page);
  await signIn(page, BOB);
  await page.goto("/requests");
  await page.getByRole("table", { name: "All change requests" }).waitFor();
  await shot("reviewer-all-change-requests");
}

/** Phase 4: review queue, decisions, own-request rule, reviewer raising. */
async function release004(page, shot) {
  await signIn(page, BOB);
  await page.goto("/review");
  await page.getByRole("table", { name: /waiting for review/i }).waitFor();
  await shot("review-queue");

  const queue = await (await page.request.get("/api/reviews/queue")).json();
  const own = queue.items.find((item) => !item.can_review);
  const first = queue.items.find((item) => item.can_review);
  await page.goto(`/review?id=${own.id}`);
  await page.getByText("another reviewer must decide it").waitFor();
  await shot("own-request-cannot-be-reviewed");

  await page.goto(`/review?id=${first.id}`);
  await page.getByRole("radio", { name: "Reject" }).check();
  await page.getByRole("button", { name: "Record decision" }).click();
  await page.getByText("There is a problem").waitFor();
  await shot("reject-needs-a-comment");

  await page
    .getByLabel("Comment")
    .fill("Use the internal load balancer and restrict the source ranges.");
  await page.getByRole("button", { name: "Record decision" }).click();
  await page.getByText("can now edit and resubmit it").waitFor();
  await shot("rejected-with-confirmation");

  await page.goto("/requests/new");
  await page
    .getByRole("heading", { level: 1, name: "Raise a change" })
    .waitFor();
  await shot("reviewer-can-raise-a-change");

  await signOut(page);
  await signIn(page, CHARLIE);
  await page.goto(`/review?id=${own.id}`);
  await page.getByRole("radio", { name: "Approve" }).check();
  await shot("second-reviewer-decides-bobs-request");
  await page.getByRole("button", { name: "Record decision" }).click();
  await page.getByText("was approved.").waitFor();
  await page.goto(`/requests/${own.id}`);
  await page.getByRole("heading", { name: "Security review" }).waitFor();
  await shot("approved-request-with-review");

  await page.setViewportSize(MOBILE);
  const next = queue.items.find(
    (item) => item.can_review && item.id !== first.id,
  );
  await page.goto(`/review?id=${next.id}`);
  await page.getByRole("table", { name: /waiting for review/i }).waitFor();
  await shot("review-queue-320px");
}

/** Phase 5: dashboard cards, filters, catalogue, admin pages, audit log. */
async function release005(page, shot) {
  await signIn(page, ALICE);
  await page.goto("/requests");
  await page.getByRole("list", { name: "Requests by status" }).waitFor();
  await shot("dashboard-cards-and-filters");

  await page
    .getByRole("link", { name: /Pending review/ })
    .first()
    .click();
  await page.getByText("match the filters").waitFor();
  await shot("filtered-by-pending-review");

  await page.goto("/requests?q=zzz");
  await page.getByText("No change requests match the filters").waitFor();
  await shot("no-matching-requests");

  await page.goto("/catalogue");
  await page
    .getByRole("table", { name: "Standard change catalogue" })
    .waitFor();
  await shot("read-only-catalogue");

  await page.setViewportSize(MOBILE);
  await page.goto("/requests");
  await page.getByRole("list", { name: "Requests by status" }).waitFor();
  await shot("dashboard-320px");
  await page.setViewportSize(DESKTOP);

  await signOut(page);
  await signIn(page, EVE);
  await page.goto("/admin/products");
  await page.getByRole("table", { name: "Products" }).waitFor();
  await shot("admin-products");

  await page.getByRole("button", { name: "Add a product" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Save" }).click();
  await page.getByText("There is a problem").waitFor();
  await shot("add-product-error-summary");
  await page.getByLabel("Name").fill("case portal");
  await page.getByRole("dialog").getByRole("button", { name: "Save" }).click();
  await page.getByText("already exists").waitFor();
  await shot("duplicate-product-name");
  await page.getByLabel("Name").fill("Payments");
  await page.getByRole("dialog").getByRole("button", { name: "Save" }).click();
  await page.getByText("Payments was added.").waitFor();
  await shot("product-added");

  await page.goto("/admin/catalogue");
  await page.getByRole("button", { name: "Deactivate SC-006" }).click();
  await page.getByText("SC-006 was deactivated.").waitFor();
  await shot("standard-change-deactivated");

  await page.getByRole("button", { name: "Add a standard change" }).click();
  await page.getByLabel("Title").fill("Log level change");
  await page
    .getByLabel("Description")
    .fill(
      "Raise or lower the log level of an existing service, with no code change.",
    );
  await shot("add-standard-change");
  await page.getByRole("dialog").getByRole("button", { name: "Save" }).click();
  await page.getByText("SC-008 was added.").waitFor();

  await page.goto("/admin/audit");
  await page.getByRole("table", { name: /audit log entries/i }).waitFor();
  await shot("audit-log");
  await page.goto("/admin/audit?action=SC_DEACTIVATED");
  await page.getByText(/entr(y|ies)$/).waitFor();
  await shot("audit-log-filtered");
}

/** Phase 6: navigation drawer, dark mode, accessibility statement, favicon. */
async function release006(page, shot) {
  const darkMode = page.getByRole("button", { name: "Dark mode" });

  await page.goto("/login");
  await page.getByRole("heading", { level: 1, name: "Sign in" }).waitFor();
  await shot("sign-in-light");
  await darkMode.click();
  await shot("sign-in-dark");
  await darkMode.click();

  await signIn(page, ALICE);
  await page.goto("/requests");
  await page.getByRole("list", { name: "Requests by status" }).waitFor();
  await shot("engineer-dashboard-with-drawer");
  await darkMode.click();
  await shot("engineer-dashboard-dark");

  await page.goto("/requests/new");
  await page.getByRole("button", { name: "Submit" }).click();
  await page.getByText("There is a problem").waitFor();
  await shot("raise-a-change-errors-dark");
  await darkMode.click();

  await page.setViewportSize(MOBILE);
  await page.goto("/requests");
  await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("button", { name: "Close menu" }).waitFor();
  await shot("navigation-menu-320px");
  await page.getByRole("button", { name: "Close menu" }).click();
  await page.setViewportSize(DESKTOP);
  await signOut(page);

  await signIn(page, BOB);
  await page.goto("/review?id=9");
  await page.getByRole("radio", { name: "Approve" }).waitFor();
  await shot("reviewer-queue-with-drawer");
  await darkMode.click();
  await shot("reviewer-queue-dark");
  await darkMode.click();
  await signOut(page);

  await signIn(page, EVE);
  await page.goto("/admin/audit");
  await page.getByRole("table", { name: /audit log entries/i }).waitFor();
  await darkMode.click();
  await shot("admin-audit-log-dark");
  await page.goto("/admin/products");
  await page.getByRole("table", { name: "Products" }).waitFor();
  await shot("admin-products-dark");
  await darkMode.click();

  await page.goto("/accessibility");
  await page.getByRole("heading", { level: 1 }).waitFor();
  await shot("accessibility-statement");

  // Keyboard: Tab from the top shows the skip link with its focus ring.
  await page.goto("/requests");
  await page.getByRole("list", { name: "Requests by status" }).waitFor();
  await page.keyboard.press("Tab");
  await shot("skip-link-focused");
}

/** Phase 7: the test reports (run the three suites first) and the statement. */
async function release007(page, shot) {
  const report = (...parts) =>
    pathToFileURL(path.join(here, "..", ...parts)).href;

  await page.goto(report("e2e", "playwright-report", "index.html"));
  await page.getByText("passed", { exact: false }).first().waitFor();
  await shot("playwright-report");

  await page.goto(report("backend", "htmlcov", "index.html"));
  await shot("backend-coverage-report");

  await page.goto(report("frontend", "coverage", "index.html"));
  await shot("frontend-coverage-report");

  await page.goto("/accessibility");
  await page.getByRole("heading", { level: 1 }).waitFor();
  await shot("accessibility-statement-live-url");
}

const RELEASES = {
  "phase-1": release001,
  "phase-2": release002,
  "phase-3": release003,
  "phase-4": release004,
  "phase-5": release005,
  "phase-6": release006,
  "phase-7": release007,
};

async function main() {
  const [release, baseURL] = process.argv.slice(2);
  const flow = RELEASES[release];
  if (!flow || !baseURL) {
    console.error(
      `Usage: node capture-screenshots.mjs <${Object.keys(RELEASES).join("|")}> <base-url>`,
    );
    process.exit(2);
  }
  const outDir = path.join(here, "..", "milestones", "screenshots", release);
  await mkdir(outDir, { recursive: true });
  // Uses the installed Google Chrome, so no browser download is needed.
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    const context = await browser.newContext({
      baseURL,
      viewport: DESKTOP,
      locale: "en-GB",
    });
    const page = await context.newPage();
    console.log(`Capturing ${release} from ${baseURL}`);
    await flow(page, shooter(page, outDir));
  } finally {
    await browser.close();
  }
}

await main();
