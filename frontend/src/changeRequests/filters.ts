import type { ChangeRequestFilters, ChangeStatus } from "../api/changeRequests";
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
