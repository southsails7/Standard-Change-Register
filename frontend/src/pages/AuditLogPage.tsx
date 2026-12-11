import Button from "@mui/material/Button";
import Link from "@mui/material/Link";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { Link as RouterLink, useSearchParams } from "react-router";

import { auditExportUrl, type AuditEntry, type AuditFilters } from "../api/audit";
import { queryString } from "../api/client";
import { AuditFilterBar } from "../audit/AuditFilterBar";
import { auditFiltersFromParams } from "../audit/filters";
import { useAuditEntries } from "../audit/hooks";
import { DataTable, type Column } from "../components/DataTable";
import { PageHeader } from "../components/PageHeader";
import { PageLayout } from "../components/PageLayout";
import { QueryStatus } from "../components/QueryState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { formatDateTime } from "../utils/dates";
import { pluralise, positiveInt } from "../utils/numbers";

const PAGE_SIZES = [25, 50, 100];

/** "reference: CR-0008 · comment: ..." for the details column. */
function describe(details: AuditEntry["details"]): string {
  if (!details) return "";
  return Object.entries(details)
    .map(
      ([key, value]) =>
        `${key}: ${Array.isArray(value) ? value.join(", ") : String(value)}`,
    )
    .join(" · ");
}

const COLUMNS: Column<AuditEntry>[] = [
  { header: "Time", render: (entry) => formatDateTime(entry.created_at), nowrap: true },
  { header: "User", render: (entry) => entry.user.name },
  { header: "Action", render: (entry) => entry.action, sx: { fontFamily: "monospace" } },
  {
    header: "Change request",
    render: (entry) =>
      entry.change_request ? (
        <Link component={RouterLink} to={`/requests/${entry.change_request.id}`}>
          {entry.change_request.reference}
        </Link>
      ) : null,
  },
  {
    header: "Details",
    render: (entry) => describe(entry.details),
    sx: { wordBreak: "break-word" },
  },
];

export function AuditLogPage() {
  useDocumentTitle("Audit log");
  const [params, setParams] = useSearchParams();
  const page = positiveInt(params.get("page")) ?? 1;
  const pageSize = positiveInt(params.get("page_size")) ?? 25;
  const filters = auditFiltersFromParams(params);
  const { data, isPending, error } = useAuditEntries(page, pageSize, filters);

  const goTo = (
    nextPage: number,
    nextSize = pageSize,
    nextFilters: AuditFilters = filters,
  ) => setParams(queryString({ page: nextPage, page_size: nextSize, ...nextFilters }));

  return (
    <PageLayout maxWidth="lg">
      <Stack spacing={3}>
        <PageHeader
          title="Audit log"
          intro="Every action in the register, newest first. Entries cannot be changed or deleted."
          action={
            <Button variant="outlined" href={auditExportUrl(filters)} download>
              Download CSV
            </Button>
          }
        />
        <AuditFilterBar
          key={params.toString()}
          filters={filters}
          onApply={(next) => goTo(1, pageSize, next)}
        />
        <QueryStatus isPending={isPending} error={error} />
        {data ? (
          <Typography role="status">
            {pluralise(data.total, "entry", "entries")}
          </Typography>
        ) : null}
        {data && data.total > 0 ? (
          <DataTable
            label="Audit log entries, newest first"
            columns={COLUMNS}
            rows={data.items}
            rowKey={(entry) => entry.id}
            paging={{
              total: data.total,
              page: data.page,
              pageSize: data.page_size,
              pageSizes: PAGE_SIZES,
              onPageChange: (next) => goTo(next),
              onPageSizeChange: (size) => goTo(1, size),
            }}
          />
        ) : null}
      </Stack>
    </PageLayout>
  );
}
