// Reading and writing the change request filters in the URL (US8: filters
// are reflected in the query string, so Back and shared links keep them).
import {
  NO_FILTERS,
  type ChangeRequestFilters,
  type ChangeStatus,
} from "../api/changeRequests";
import { STATUS_STYLES } from "./statuses";

/** Statuses a request can be stored in (`submitted` is transient). */
export const FILTER_STATUSES = (Object.keys(STATUS_STYLES) as ChangeStatus[]).filter(
  (status) => status !== "submitted",
);

/** The four dashboard cards agreed for the wireframe (section 17, row 2). */
export const CARD_STATUSES = [
  "auto_approved",
  "pending_review",
  "approved",
  "rejected",
] as const;

export function filtersFromParams(params: URLSearchParams): ChangeRequestFilters {
  const status = params.get("status") ?? "";
  return {
    q: params.get("q") ?? "",
    status: (FILTER_STATUSES as string[]).includes(status)
      ? (status as ChangeStatus)
      : "",
    product_id: params.get("product_id") ?? "",
    planned_from: params.get("planned_from") ?? "",
    planned_to: params.get("planned_to") ?? "",
  };
}

/** Query string values for the filters that are set (page resets to 1). */
export function paramsFromFilters(
  filters: ChangeRequestFilters,
  pageSize: number,
): Record<string, string> {
  const params: Record<string, string> = { page: "1", page_size: String(pageSize) };
  for (const [key, value] of Object.entries(filters)) {
    if (value !== "") params[key] = value.trim();
  }
  return params;
}

export function hasFilters(filters: ChangeRequestFilters): boolean {
  return Object.entries(filters).some(
    ([key, value]) => value !== NO_FILTERS[key as keyof ChangeRequestFilters],
  );
}
