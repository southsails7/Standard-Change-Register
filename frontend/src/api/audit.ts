// The audit log screen and CSV export (US9). Read-only.
import type { Page } from "./changeRequests";
import { apiGet } from "./client";

export interface AuditEntry {
  id: number;
  created_at: string;
  action: string;
  user: { id: number; name: string };
  change_request: { id: number; reference: string } | null;
  details: Record<string, unknown> | null;
}

/** Filters; empty strings mean "any". `from` and `to` are UK dates. */
export interface AuditFilters {
  q: string;
  action: string;
  from: string;
  to: string;
}

export const NO_AUDIT_FILTERS: AuditFilters = { q: "", action: "", from: "", to: "" };

/** Every action the audit log records, for the filter (matches the server). */
export const AUDIT_ACTIONS = [
  "LOGIN_SUCCESS",
  "LOGIN_FAILED",
  "ACCOUNT_LOCKED",
  "LOGOUT",
  "CR_CREATED",
  "CR_UPDATED",
  "CR_SUBMITTED",
  "CR_AUTO_APPROVED",
  "CR_SENT_FOR_REVIEW",
  "CR_APPROVED",
  "CR_REJECTED",
  "CR_IMPLEMENTED",
  "REVIEW_BLOCKED",
  "PRODUCT_CREATED",
  "PRODUCT_UPDATED",
  "PRODUCT_DEACTIVATED",
  "PRODUCT_REACTIVATED",
  "SC_CREATED",
  "SC_UPDATED",
  "SC_DEACTIVATED",
  "SC_REACTIVATED",
  "AUDIT_EXPORTED",
] as const;

function filterParams(filters: AuditFilters): URLSearchParams {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== "") params.set(key, value);
  }
  return params;
}

export function listAuditEntries(page: number, pageSize: number, filters: AuditFilters) {
  const params = filterParams(filters);
  params.set("page", String(page));
  params.set("page_size", String(pageSize));
  return apiGet<Page<AuditEntry>>(`/api/audit?${params.toString()}`);
}

/** Link for downloading the matching entries as CSV (a plain GET, so the
 *  browser handles the download and the session cookie). */
export function auditExportUrl(filters: AuditFilters): string {
  const query = filterParams(filters).toString();
  return `/api/audit/export.csv${query ? `?${query}` : ""}`;
}
