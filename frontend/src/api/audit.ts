import { apiGet, queryString, type Page } from "./client";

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

/** Every action the audit log records, for the filter. Must match the server's
 *  AuditAction: backend/tests/unit/test_frontend_contract.py checks it. */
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

export function listAuditEntries(page: number, pageSize: number, filters: AuditFilters) {
  const query = queryString({ ...filters, page, page_size: pageSize });
  return apiGet<Page<AuditEntry>>(`/api/audit?${query}`);
}

/** Link for downloading the matching entries as CSV (a plain GET, so the
 *  browser handles the download and the session cookie). */
export function auditExportUrl(filters: AuditFilters): string {
  const query = queryString({ ...filters });
  return `/api/audit/export.csv${query ? `?${query}` : ""}`;
}
