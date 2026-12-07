import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { ChangeStatus } from "../src/api/changeRequests";
import { PALETTES } from "../src/theme/theme";
import {
  riskLabel,
  STATUS_COLOURS_DARK,
  STATUS_STYLES,
} from "../src/changeRequests/statuses";
import { StatusChip } from "../src/components/StatusChip";
import { formatDate, todayInLondon } from "../src/utils/dates";
import { contrast } from "./contrast";

const STATUSES = Object.keys(STATUS_STYLES) as ChangeStatus[];

describe("status chips (US4)", () => {
  it.each(STATUSES)("%s shows its text label, not just a colour", (status) => {
    render(<StatusChip status={status} />);

    expect(screen.getByText(STATUS_STYLES[status].label)).toBeInTheDocument();
  });

  it.each(STATUSES)("%s text meets WCAG AA contrast (4.5:1)", (status) => {
    const { background, text } = STATUS_STYLES[status];

    expect(contrast(background, text)).toBeGreaterThanOrEqual(4.5);
  });

  it.each(STATUSES)("%s text meets 4.5:1 in dark mode too", (status) => {
    const { background, text } = STATUS_COLOURS_DARK[status];

    expect(contrast(background, text)).toBeGreaterThanOrEqual(4.5);
  });

  it.each(STATUSES)("%s chip border meets 3:1 on cards in both modes", (status) => {
    expect(
      contrast(STATUS_STYLES[status].text, PALETTES.light.paper),
    ).toBeGreaterThanOrEqual(3);
    expect(
      contrast(STATUS_COLOURS_DARK[status].text, PALETTES.dark.paper),
    ).toBeGreaterThanOrEqual(3);
  });

  it("gives every status a different label", () => {
    const labels = STATUSES.map((status) => STATUS_STYLES[status].label);

    expect(new Set(labels).size).toBe(STATUSES.length);
  });

  it("describes risk in words", () => {
    expect(riskLabel("low")).toBe("Low");
    expect(riskLabel("high")).toBe("High");
    expect(riskLabel(null)).toBe("Not classified yet");
  });
});

describe("dates", () => {
  it("uses the UK date, not the UTC date", () => {
    // 23:30 UTC on 7 June is 00:30 on 8 June in London (BST).
    expect(todayInLondon(new Date("2026-06-07T23:30:00Z"))).toBe("2026-06-08");
    expect(todayInLondon(new Date("2026-12-07T23:30:00Z"))).toBe("2026-12-07");
  });

  it("formats dates the UK way", () => {
    expect(formatDate("2026-12-08")).toBe("8 Dec 2026");
  });
});
