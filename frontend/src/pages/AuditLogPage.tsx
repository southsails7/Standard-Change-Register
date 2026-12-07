// Admin: the audit log (US9). Read-only, newest first, filterable by text,
// action and UK date range (kept in the URL), with a CSV download of the
// matching entries.
import Button from "@mui/material/Button";
import Link from "@mui/material/Link";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TablePagination from "@mui/material/TablePagination";
import TableRow from "@mui/material/TableRow";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link as RouterLink, useSearchParams } from "react-router";

import {
  AUDIT_ACTIONS,
  auditExportUrl,
  listAuditEntries,
  NO_AUDIT_FILTERS,
  type AuditEntry,
  type AuditFilters,
} from "../api/audit";
import { PageLayout } from "../components/PageLayout";
import { LoadError, Loading } from "../components/QueryState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { formatDateTime } from "../utils/dates";

const PAGE_SIZES = [25, 50, 100];
const RANGE_MESSAGE = "To must be the same as or after from";

function positiveInt(value: string | null, fallback: number): number {
  const number = Number(value);
  return Number.isInteger(number) && number > 0 ? number : fallback;
}

function filtersFrom(params: URLSearchParams): AuditFilters {
  return {
    q: params.get("q") ?? "",
    action: params.get("action") ?? "",
    from: params.get("from") ?? "",
    to: params.get("to") ?? "",
  };
}

function toParams(filters: AuditFilters, page: number, pageSize: number) {
  const params: Record<string, string> = {
    page: String(page),
    page_size: String(pageSize),
  };
  for (const [key, value] of Object.entries(filters)) {
    if (value.trim() !== "") params[key] = value.trim();
  }
  return params;
}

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

function AuditFilterBar({
  filters,
  onApply,
}: {
  filters: AuditFilters;
  onApply: (filters: AuditFilters) => void;
}) {
  const [draft, setDraft] = useState(filters);
  const [rangeError, setRangeError] = useState(false);
  const set = (key: keyof AuditFilters) => (event: React.ChangeEvent<HTMLInputElement>) =>
    setDraft({ ...draft, [key]: event.target.value });

  return (
    <Paper
      component="form"
      role="search"
      aria-label="Filter the audit log"
      noValidate
      sx={{ p: 2 }}
      onSubmit={(event) => {
        event.preventDefault();
        const outOfOrder = draft.from !== "" && draft.to !== "" && draft.to < draft.from;
        setRangeError(outOfOrder);
        if (!outOfOrder) onApply(draft);
      }}
    >
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={2}
        sx={{ alignItems: { md: "flex-start" } }}
      >
        <TextField
          id="audit-q"
          label="Search"
          helperText="User, action, reference or details"
          value={draft.q}
          onChange={set("q")}
          slotProps={{ htmlInput: { maxLength: 100 } }}
          sx={{ flex: 2 }}
        />
        <TextField
          id="audit-action"
          label="Action"
          select
          value={draft.action}
          onChange={set("action")}
          slotProps={{ select: { native: true }, inputLabel: { shrink: true } }}
          sx={{ flex: 1, minWidth: 200 }}
        >
          <option value="">Any action</option>
          {AUDIT_ACTIONS.map((action) => (
            <option key={action} value={action}>
              {action}
            </option>
          ))}
        </TextField>
        <TextField
          id="audit-from"
          label="From"
          type="date"
          value={draft.from}
          onChange={set("from")}
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <TextField
          id="audit-to"
          label="To"
          type="date"
          value={draft.to}
          onChange={set("to")}
          error={rangeError}
          helperText={rangeError ? RANGE_MESSAGE : undefined}
          slotProps={{ inputLabel: { shrink: true } }}
        />
      </Stack>
      <Stack direction="row" spacing={2} sx={{ mt: 2 }}>
        <Button type="submit" variant="contained">
          Apply filters
        </Button>
        <Button
          type="button"
          variant="outlined"
          onClick={() => {
            setDraft(NO_AUDIT_FILTERS);
            setRangeError(false);
            onApply(NO_AUDIT_FILTERS);
          }}
        >
          Clear filters
        </Button>
      </Stack>
    </Paper>
  );
}

export function AuditLogPage() {
  useDocumentTitle("Audit log");
  const [params, setParams] = useSearchParams();
  const page = positiveInt(params.get("page"), 1);
  const pageSize = positiveInt(params.get("page_size"), 25);
  const filters = filtersFrom(params);
  const { data, isPending, error } = useQuery({
    queryKey: ["audit", page, pageSize, filters],
    queryFn: () => listAuditEntries(page, pageSize, filters),
    placeholderData: keepPreviousData,
  });

  return (
    <PageLayout maxWidth="lg">
      <Stack spacing={3}>
        <Stack
          direction={{ xs: "column", sm: "row" }}
          spacing={2}
          sx={{ justifyContent: "space-between", alignItems: { sm: "center" } }}
        >
          <div>
            <Typography variant="h4" component="h1" gutterBottom>
              Audit log
            </Typography>
            <Typography>
              Every action in the register, newest first. Entries cannot be changed or
              deleted.
            </Typography>
          </div>
          <Button variant="outlined" href={auditExportUrl(filters)} download>
            Download CSV
          </Button>
        </Stack>
        <AuditFilterBar
          key={params.toString()}
          filters={filters}
          onApply={(next) => setParams(toParams(next, 1, pageSize))}
        />
        {isPending ? <Loading /> : null}
        {error ? <LoadError error={error} /> : null}
        {data ? (
          <Typography role="status">
            {data.total === 1 ? "1 entry" : `${data.total} entries`}
          </Typography>
        ) : null}
        {data && data.total > 0 ? (
          <Paper>
            <TableContainer>
              <Table aria-label="Audit log entries, newest first">
                <TableHead>
                  <TableRow>
                    <TableCell>Time</TableCell>
                    <TableCell>User</TableCell>
                    <TableCell>Action</TableCell>
                    <TableCell>Change request</TableCell>
                    <TableCell>Details</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {data.items.map((entry) => (
                    <TableRow key={entry.id}>
                      <TableCell sx={{ whiteSpace: "nowrap" }}>
                        {formatDateTime(entry.created_at)}
                      </TableCell>
                      <TableCell>{entry.user.name}</TableCell>
                      <TableCell sx={{ fontFamily: "monospace" }}>
                        {entry.action}
                      </TableCell>
                      <TableCell>
                        {entry.change_request ? (
                          <Link
                            component={RouterLink}
                            to={`/requests/${entry.change_request.id}`}
                          >
                            {entry.change_request.reference}
                          </Link>
                        ) : null}
                      </TableCell>
                      <TableCell sx={{ wordBreak: "break-word" }}>
                        {describe(entry.details)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
            <TablePagination
              component="div"
              count={data.total}
              page={data.page - 1}
              rowsPerPage={data.page_size}
              rowsPerPageOptions={PAGE_SIZES}
              onPageChange={(_, zeroBased) =>
                setParams(toParams(filters, zeroBased + 1, pageSize))
              }
              onRowsPerPageChange={(event) =>
                setParams(toParams(filters, 1, Number(event.target.value)))
              }
              labelRowsPerPage="Rows per page"
            />
          </Paper>
        ) : null}
      </Stack>
    </PageLayout>
  );
}
