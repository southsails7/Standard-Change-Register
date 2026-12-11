// Test data shaped like the API's responses.
import type { Product, StandardChange } from "../src/api/catalogue";
import type { ChangeRequest, ChangeRequestDetail } from "../src/api/changeRequests";
import type { Page } from "../src/api/client";
import { todayInLondon } from "../src/utils/dates";

export const REVIEWER = {
  id: 2,
  name: "Bob W",
  email: "bob.w@standardchangeregister.com",
  role: "reviewer",
} as const;

export const REVIEWER2 = {
  id: 4,
  name: "Charlie W",
  email: "charlie.w@standardchangeregister.com",
  role: "reviewer",
} as const;

export const ADMIN = {
  id: 3,
  name: "Eve W",
  email: "eve.w@standardchangeregister.com",
  role: "admin",
} as const;

export const PRODUCTS: Product[] = [
  { id: 1, name: "Case Portal", description: null },
  { id: 3, name: "Citizen Notifications", description: null },
];

export const STANDARD_CHANGES: StandardChange[] = [
  { id: 1, code: "SC-001", title: "Static content update", description: null },
  { id: 4, code: "SC-004", title: "Minor user interface change", description: null },
];

/** The catalogue endpoints, ready to spread into `mockApi`. */
export const CATALOGUE_ROUTES = {
  "GET /api/products": { body: { items: PRODUCTS } },
  "GET /api/standard-changes": { body: { items: STANDARD_CHANGES } },
};

/** YYYY-MM-DD `days` after today in London. */
export function daysFromToday(days: number): string {
  const date = new Date(`${todayInLondon()}T12:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

export function makeChange(overrides: Partial<ChangeRequest> = {}): ChangeRequest {
  return {
    id: 13,
    reference: "CR-0013",
    title: "Add reset button",
    description: "Adds a reset button to the search form.",
    status: "draft",
    risk_level: null,
    planned_date: "2026-12-20",
    created_at: "2026-12-07T14:05:00Z",
    updated_at: "2026-12-07T14:05:00Z",
    product: { id: 1, name: "Case Portal" },
    requester: { id: 1, name: "Alice W" },
    standard_change: { id: 4, code: "SC-004", title: "Minor user interface change" },
    ...overrides,
  };
}

export function makeDetail(
  overrides: Partial<ChangeRequestDetail> = {},
): ChangeRequestDetail {
  return { ...makeChange(overrides), reviews: [], actions: [], ...overrides };
}

export function pageOf(
  items: ChangeRequest[],
  overrides: Partial<Page<ChangeRequest>> = {},
) {
  return {
    items,
    total: items.length,
    page: 1,
    page_size: 20,
    pages: 1,
    ...overrides,
  };
}
