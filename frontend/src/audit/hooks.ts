import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { listAuditEntries, type AuditFilters } from "../api/audit";

export const auditKeys = {
  list: (page: number, pageSize: number, filters: AuditFilters) =>
    ["audit", page, pageSize, filters] as const,
};

export function useAuditEntries(page: number, pageSize: number, filters: AuditFilters) {
  return useQuery({
    queryKey: auditKeys.list(page, pageSize, filters),
    queryFn: () => listAuditEntries(page, pageSize, filters),
    placeholderData: keepPreviousData,
  });
}
