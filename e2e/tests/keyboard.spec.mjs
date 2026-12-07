// Keyboard-only use (section 13, WCAG 2.1.1 and 2.4.7): raising a change from
// sign-in to confirmation without touching the mouse, plus the skip link and
// the small-screen navigation menu.
import { expect, test } from "@playwright/test";

import { ACCOUNTS, daysFromToday, uniqueTitle } from "./support.mjs";

/** Presses Tab until `locator` has focus, proving it can be reached by
 *  keyboard (fails after `max` presses). */
async function tabTo(page, locator, max = 40) {
  for (let presses = 0; presses < max; presses += 1) {
    if (await locator.evaluate((element) => element === document.activeElement))
      return;
    await page.keyboard.press("Tab");
  }
  throw new Error(`Could not reach ${locator} with the Tab key`);
}

test("raise a change using only the keyboard", async ({ page }) => {
  const title = uniqueTitle("Keyboard only");
  await page.goto("/login");

  await tabTo(page, page.getByLabel("Email address"));
  await page.keyboard.type(ACCOUNTS.alice.email);
  await page.keyboard.press("Tab");
  await page.keyboard.type(ACCOUNTS.alice.password);
  await page.keyboard.press("Enter");
  await expect(
    page.getByRole("heading", { level: 1, name: "My change requests" }),
  ).toBeVisible();

  // The drawer's "Raise a change" link.
  await tabTo(
    page,
    page
      .getByRole("navigation", { name: "Main" })
      .getByRole("link", { name: "Raise a change" }),
  );
  await page.keyboard.press("Enter");
  await expect(
    page.getByRole("heading", { level: 1, name: "Raise a change" }),
  ).toBeVisible();

  await tabTo(page, page.getByLabel("Product"));
  await page.keyboard.press("ArrowDown"); // native select: the first product
  await expect(page.getByLabel("Product")).not.toHaveValue("");

  await tabTo(page, page.getByLabel("Planned date"));
  const [year, month, day] = daysFromToday(7).split("-");
  await page.keyboard.type(`${day}${month}${year}`); // en-GB: dd mm yyyy

  await tabTo(page, page.getByLabel("Title"));
  await page.keyboard.type(title);
  await tabTo(page, page.getByLabel("Description"));
  await page.keyboard.type(
    "Raised with the keyboard only. Front end only, no data change.",
  );

  // Radio group: Tab reaches it, arrow keys choose within it.
  await tabTo(page, page.getByRole("radio").first());
  const target = page.getByLabel("SC-004 Minor user interface change");
  for (
    let presses = 0;
    presses < 10 && !(await target.isChecked());
    presses += 1
  ) {
    await page.keyboard.press("ArrowDown");
  }
  await expect(target).toBeChecked();
  await expect(page.getByText("so it will be auto-approved")).toBeVisible();

  await tabTo(page, page.getByRole("button", { name: "Submit" }));
  await page.keyboard.press("Enter");

  await expect(
    page.getByText(/CR-\d{4} matched SC-004 and was auto-approved\./),
  ).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toContainText(title);
});

test("the first Tab shows the skip link, which moves focus to the content", async ({
  page,
}) => {
  await page.goto("/accessibility");
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: "Skip to main content" });

  await expect(skip).toBeFocused();
  await expect(skip).toBeInViewport();
  await page.keyboard.press("Enter");

  await expect(page.locator("#main-content")).toBeFocused();
});

test.describe("at 320px wide", () => {
  test.use({ viewport: { width: 320, height: 640 } });

  test("the navigation menu opens and closes with the keyboard", async ({
    page,
  }) => {
    await page.goto("/login");
    await page.getByLabel("Email address").fill(ACCOUNTS.alice.email);
    await page.getByLabel("Password").fill(ACCOUNTS.alice.password);
    await page.getByRole("button", { name: "Sign in" }).click();

    // By aria-controls: while the drawer is open the rest of the page is
    // hidden from assistive technology, so a role query would not find it.
    const menu = page.locator('[aria-controls="mobile-navigation"]');
    await expect(menu).toHaveText("Menu");
    await tabTo(page, menu);
    await expect(page.getByRole("navigation", { name: "Main" })).toBeHidden();
    await page.keyboard.press("Enter");
    await expect(menu).toHaveAttribute("aria-expanded", "true");
    await expect(
      page.getByRole("link", { name: "Standard change catalogue" }),
    ).toBeVisible();

    await page.keyboard.press("Escape");

    await expect(menu).toHaveAttribute("aria-expanded", "false");
    await expect(menu).toBeFocused(); // focus returns to the button
  });
});
