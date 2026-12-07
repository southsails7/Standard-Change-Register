// End-to-end workflows through the real container (section 13), one per
// user story group. See docs/TEST_PLAN.md for the mapping to US1-US10.
import { expect, test } from "@playwright/test";

import {
  ACCOUNTS,
  pageAs,
  raiseChange,
  signIn,
  SOMETHING_ELSE,
  uniqueTitle,
} from "./support.mjs";

test.describe("US1 sign in and roles", () => {
  test("a wrong email or password is refused without saying which", async ({
    page,
  }) => {
    await page.goto("/login");
    await page
      .getByLabel("Email address")
      .fill("nobody@standardchangeregister.com");
    await page.getByLabel("Password").fill("not-a-real-password");
    await page.getByRole("button", { name: "Sign in" }).click();

    await expect(
      page.getByText("Email address or password is incorrect."),
    ).toBeVisible();
    await expect(page).toHaveURL(/\/login$/);
  });

  test("signing in goes to the dashboard; signing out returns to sign in", async ({
    page,
  }) => {
    await signIn(page, ACCOUNTS.alice);
    await expect(page).toHaveURL(/\/requests$/);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      "My change requests",
    );

    await page.getByRole("button", { name: "Sign out" }).click();

    await expect(page.getByText("You have signed out.")).toBeVisible();
    await page.goto("/requests");
    await expect(page).toHaveURL(/\/login$/); // the session really ended
  });

  test("an engineer cannot open admin pages", async ({ page }) => {
    await signIn(page, ACCOUNTS.alice);
    await page.goto("/admin/audit");

    await expect(
      page.getByRole("heading", {
        name: "You do not have permission to view this page",
      }),
    ).toBeVisible();
  });
});

test.describe("US2, US3 raise a change", () => {
  test("a change matching the catalogue is auto-approved", async ({ page }) => {
    await signIn(page, ACCOUNTS.alice);
    await page.goto("/requests/new");
    await page.getByLabel("SC-004 Minor user interface change").check();
    await expect(page.getByText("so it will be auto-approved")).toBeVisible();

    const { reference } = await raiseChange(page, {
      title: uniqueTitle("E2E auto-approved"),
      type: "SC-004 Minor user interface change",
    });

    await expect(
      page.getByText(`${reference} matched SC-004 and was auto-approved.`),
    ).toBeVisible();
    await expect(
      page.getByText("Auto-approved", { exact: true }).first(),
    ).toBeVisible();
  });
});

test.describe("US5, US6 security review", () => {
  test("a reviewer must give a reason to reject, then the engineer sees it", async ({
    browser,
  }) => {
    const alice = await pageAs(browser, ACCOUNTS.alice);
    const { id, reference } = await raiseChange(alice, {
      title: uniqueTitle("E2E needs review"),
      type: SOMETHING_ELSE,
    });
    await expect(
      alice.getByText(`${reference} was sent to a security reviewer.`),
    ).toBeVisible();

    const bob = await pageAs(browser, ACCOUNTS.bob);
    await bob.goto("/review");
    await expect(bob.getByRole("link", { name: reference })).toBeVisible(); // in the queue
    await bob.goto(`/review?id=${id}`);
    await bob.getByRole("radio", { name: "Reject" }).check();
    await bob.getByRole("button", { name: "Record decision" }).click();
    await expect(
      bob.getByRole("link", {
        name: "Enter a comment explaining why you are rejecting it",
      }),
    ).toBeVisible(); // blocked without a comment (rule 6)

    const comment =
      "Use the existing button component so it is keyboard accessible.";
    await bob.getByLabel(/^Comment/).fill(comment);
    await bob.getByRole("button", { name: "Record decision" }).click();
    await expect(
      bob.getByText(`${reference} was rejected.`, { exact: false }),
    ).toBeVisible();

    await alice.goto(`/requests/${id}`);
    await expect(
      alice.getByText("Rejected", { exact: true }).first(),
    ).toBeVisible();
    await expect(alice.getByText(comment)).toBeVisible();
    await alice.context().close();
    await bob.context().close();
  });

  test("a reviewer cannot review their own request", async ({ page }) => {
    await signIn(page, ACCOUNTS.bob);
    const found = await (
      await page.request.get("/api/change-requests?q=CR-0013")
    ).json();
    const own = found.items[0];

    await page.goto(`/review?id=${own.id}`);

    await expect(
      page.getByText(
        "You raised this request, so another reviewer must decide it.",
      ),
    ).toBeVisible();
    await expect(page.getByRole("radio", { name: "Approve" })).toHaveCount(0);
  });
});

/** Makes sure a catalogue entry is active or not, via the admin screen. */
async function setActive(eve, code, active) {
  await eve.goto("/admin/catalogue");
  await eve.getByRole("table", { name: "Standard change catalogue" }).waitFor();
  const button = eve.getByRole("button", {
    name: `${active ? "Reactivate" : "Deactivate"} ${code}`,
  });
  if (await button.isVisible()) {
    await button.click();
    await expect(
      eve.getByText(`${code} was ${active ? "reactivated" : "deactivated"}.`),
    ).toBeVisible();
  }
}

test.describe("US7 admin catalogue", () => {
  test("a deactivated standard change disappears from the form", async ({
    browser,
  }) => {
    const entry = "SC-002 Copy or typo correction";
    const eve = await pageAs(browser, ACCOUNTS.eve);
    const alice = await pageAs(browser, ACCOUNTS.alice);
    try {
      await setActive(eve, "SC-002", true); // in case an earlier run stopped half-way
      await alice.goto("/requests/new");
      await expect(alice.getByLabel(entry)).toBeVisible();

      await setActive(eve, "SC-002", false);

      await alice.reload();
      await expect(
        alice.getByLabel("SC-004 Minor user interface change"),
      ).toBeVisible();
      await expect(alice.getByLabel(entry)).toHaveCount(0);
    } finally {
      // Leave the catalogue as it was, so the suite can be run again.
      await setActive(eve, "SC-002", true);
      await eve.context().close();
      await alice.context().close();
    }
  });
});

test.describe("US4, US8 dashboard and filters", () => {
  test("a status card filters the list, and the filter is in the URL", async ({
    page,
  }) => {
    await signIn(page, ACCOUNTS.alice);
    await page
      .getByRole("link", { name: /Pending review/ })
      .first()
      .click();

    await expect(page).toHaveURL(/status=pending_review/);
    await expect(page.getByText(/match the filters/)).toBeVisible();
    const chips = page
      .getByRole("table")
      .getByText(
        /^(Draft|Auto-approved|Pending review|Approved|Rejected|Implemented)$/,
      );
    await expect(chips.first()).toBeVisible();
    for (const text of await chips.allTextContents())
      expect(text).toBe("Pending review");
  });

  test("search finds a request by reference", async ({ page }) => {
    await signIn(page, ACCOUNTS.bob);
    await page.goto("/requests");
    await page.getByLabel("Search").fill("CR-0005");
    await page.getByRole("button", { name: "Apply filters" }).click();

    await expect(page).toHaveURL(/q=CR-0005/);
    await expect(
      page.getByText("1 change request match the filters"),
    ).toBeVisible();
    await expect(page.getByRole("link", { name: "CR-0005" })).toBeVisible();
  });
});

test.describe("US9 audit log", () => {
  test("an admin sees the trail for a request and can download it as CSV", async ({
    browser,
  }) => {
    const alice = await pageAs(browser, ACCOUNTS.alice);
    const { reference } = await raiseChange(alice, {
      title: uniqueTitle("E2E audited"),
      type: "SC-004 Minor user interface change",
    });
    await alice.context().close();

    const eve = await pageAs(browser, ACCOUNTS.eve);
    await eve.goto(`/admin/audit?q=${reference}`);
    const table = eve.getByRole("table", { name: /audit log entries/i });
    await expect(table.getByText("CR_AUTO_APPROVED")).toBeVisible();
    await expect(table.getByText("CR_SUBMITTED")).toBeVisible();
    await expect(table.getByText("CR_CREATED")).toBeVisible();

    const [download] = await Promise.all([
      eve.waitForEvent("download"),
      eve.getByRole("link", { name: "Download CSV" }).click(),
    ]);
    expect(download.suggestedFilename()).toMatch(
      /^audit-log-\d{4}-\d{2}-\d{2}\.csv$/,
    );
    const csv = await (
      await import("node:fs/promises")
    ).readFile(await download.path(), "utf-8");
    expect(csv.split("\n")[0].trim()).toBe(
      "time_utc,user,action,change_request,details",
    );
    expect(csv).toContain(reference);
    await eve.context().close();
  });
});
