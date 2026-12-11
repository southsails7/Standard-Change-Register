import type { AuditFilters } from "../api/audit";

export function auditFiltersFromParams(params: URLSearchParams): AuditFilters {
  return {
    q: params.get("q") ?? "",
    action: params.get("action") ?? "",
    from: params.get("from") ?? "",
    to: params.get("to") ?? "",
  };
}
