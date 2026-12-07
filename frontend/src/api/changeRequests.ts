// API calls and types for change requests and the dashboard (US2–US4, US8).
import { apiGet, apiPatch, apiPost } from "./client";

export type ChangeStatus =
  | "draft"
  | "submitted"
  | "auto_approved"
  | "pending_review"
  | "approved"
  | "rejected"
  | "implemented";

export type RiskLevel = "low" | "high";

/** What the signed-in user may do next (decided by the server). */
export type ChangeAction = "edit" | "submit" | "implement" | "review";

interface Named {
  id: number;
  name: string;
}

export interface StandardChangeSummary {
  id: number;
  code: string;
  title: string;
}

export interface Review {
  id: number;
  decision: "approved" | "rejected";
  comment: string | null;
  decided_at: string;
  reviewer: Named;
}

export interface ChangeRequest {
  id: number;
  reference: string;
  title: string;
  description: string;
  status: ChangeStatus;
  risk_level: RiskLevel | null;
  planned_date: string; // YYYY-MM-DD
  created_at: string; // ISO 8601, UTC
  updated_at: string;
  product: Named;
  requester: Named;
  standard_change: StandardChangeSummary | null;
}

export interface ChangeRequestDetail extends ChangeRequest {
  reviews: Review[];
  actions: ChangeAction[];
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

/** Body for creating a request; `standard_change_id: null` is "Something else". */
export interface ChangeRequestInput {
  product_id: number;
  title: string;
  description: string;
  planned_date: string;
  standard_change_id: number | null;
}

const BASE = "/api/change-requests";

/** Filters for the change request list (US8); empty strings mean "any". */
export interface ChangeRequestFilters {
  q: string;
  status: ChangeStatus | "";
  product_id: string;
  planned_from: string;
  planned_to: string;
}

export const NO_FILTERS: ChangeRequestFilters = {
  q: "",
  status: "",
  product_id: "",
  planned_from: "",
  planned_to: "",
};

/** `?page=1&page_size=20&status=...`, leaving out filters that are not set. */
export function listQuery(
  page: number,
  pageSize: number,
  filters: ChangeRequestFilters = NO_FILTERS,
): string {
  const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
  for (const [key, value] of Object.entries(filters)) {
    if (value !== "") params.set(key, value);
  }
  return params.toString();
}

/** One page of change requests, newest first (scoped by role on the server). */
export function listChangeRequests(
  page: number,
  pageSize: number,
  filters: ChangeRequestFilters = NO_FILTERS,
) {
  return apiGet<Page<ChangeRequest>>(`${BASE}?${listQuery(page, pageSize, filters)}`);
}

export interface DashboardCounts {
  counts: Record<Exclude<ChangeStatus, "submitted">, number>;
  total: number;
}

/** Requests per status for the dashboard cards (scoped like the list). */
export function getDashboardCounts() {
  return apiGet<DashboardCounts>("/api/dashboard/counts");
}

export function getChangeRequest(id: number) {
  return apiGet<ChangeRequestDetail>(`${BASE}/${id}`);
}

export function createChangeRequest(body: ChangeRequestInput) {
  return apiPost<ChangeRequestDetail>(BASE, body);
}

export function updateChangeRequest(id: number, body: Partial<ChangeRequestInput>) {
  return apiPatch<ChangeRequestDetail>(`${BASE}/${id}`, body);
}

export function submitChangeRequest(id: number) {
  return apiPost<ChangeRequestDetail>(`${BASE}/${id}/submit`);
}

export function implementChangeRequest(id: number) {
  return apiPost<ChangeRequestDetail>(`${BASE}/${id}/implement`);
}
