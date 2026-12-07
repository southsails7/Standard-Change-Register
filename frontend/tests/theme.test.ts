// Verifies the colour pairs in both themes meet WCAG 2.2 AA: 4.5:1 for text
// (1.4.3) and 3:1 for control boundaries and focus rings (1.4.11).
import { describe, expect, it } from "vitest";

import { PALETTES } from "../src/theme/theme";
import { contrast } from "./contrast";

const MODES = ["light", "dark"] as const;

describe.each(MODES)("%s theme", (mode) => {
  const c = PALETTES[mode];

  it.each([
    ["text", c.text],
    ["secondary text", c.textSecondary],
    ["links (primary)", c.primary],
    ["error messages", c.error],
    ["success", c.success],
    ["warning", c.warning],
    ["info", c.info],
  ])("%s meets 4.5:1 on the page and on cards", (_, colour) => {
    expect(contrast(colour, c.background)).toBeGreaterThanOrEqual(4.5);
    expect(contrast(colour, c.paper)).toBeGreaterThanOrEqual(4.5);
  });

  it("button text meets 4.5:1 on primary buttons", () => {
    expect(contrast(c.primaryText, c.primary)).toBeGreaterThanOrEqual(4.5);
  });

  it("the current page in the drawer meets 4.5:1", () => {
    expect(contrast(c.selectedText, c.selectedBackground)).toBeGreaterThanOrEqual(4.5);
  });

  it("initials meet 4.5:1", () => {
    expect(contrast(c.avatarText, c.avatar)).toBeGreaterThanOrEqual(4.5);
  });

  it("input borders and focus rings meet 3:1", () => {
    for (const surface of [c.background, c.paper]) {
      expect(contrast(c.controlBorder, surface)).toBeGreaterThanOrEqual(3);
      expect(contrast(c.focus, surface)).toBeGreaterThanOrEqual(3);
    }
  });
});

it("the light app bar's focus ring meets 3:1 on the blue bar", () => {
  expect(
    contrast(PALETTES.light.appBarFocus, PALETTES.light.primary),
  ).toBeGreaterThanOrEqual(3);
});
