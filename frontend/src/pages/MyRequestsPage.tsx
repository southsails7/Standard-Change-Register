import Button from "@mui/material/Button";
import Link from "@mui/material/Link";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { Link as RouterLink, useSearchParams } from "react-router";

import type { ChangeRequest, ChangeRequestFilters } from "../api/changeRequests";
import { queryString } from "../api/client";
import { CAN_RAISE } from "../auth/roles";
import { useCurrentUser } from "../auth/useAuth";
import { FilterBar } from "../changeRequests/FilterBar";
import { filtersFromParams } from "../changeRequests/filters";
import {
  useChangeRequests,
  useDashboardCounts,
  useProducts,
} from "../changeRequests/hooks";
import { StatusCards } from "../changeRequests/StatusCards";
import { DataTable, type Column } from "../components/DataTable";
import { PageHeader } from "../components/PageHeader";
import { PageLayout } from "../components/PageLayout";
import { EmptyState, QueryStatus } from "../components/QueryState";
import { StatusChip } from "../components/StatusChip";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { hasValues } from "../hooks/useFilterDraft";
import { formatDate } from "../utils/dates";
import { pluralise, positiveInt } from "../utils/numbers";

const PAGE_SIZES = [10, 20, 50];

function columnsFor(showRequester: boolean): Column<ChangeRequest>[] {
  const columns: Column<ChangeRequest>[] = [
    {
      header: "Reference",
      render: (change) => (
        <Link component={RouterLink} to={`/requests/${change.id}`}>
          {change.reference}
        </Link>
      ),
    },
    { header: "Title", render: (change) => change.title },
    { header: "Product", render: (change) => change.product.name },
    { header: "Raised by", render: (change) => change.requester.name },
    {
      header: "Planned date",
      render: (change) => formatDate(change.planned_date),
      nowrap: true,
    },
    { header: "Status", render: (change) => <StatusChip status={change.status} /> },
  ];
  return showRequester
    ? columns
    : columns.filter((column) => column.header !== "Raised by");
}

export function MyRequestsPage() {
  const { data: user } = useCurrentUser();
  const isEngineer = user?.role === "engineer";
  const canRaise = user ? CAN_RAISE.includes(user.role) : false;
  const heading = isEngineer ? "My change requests" : "All change requests";
  useDocumentTitle(heading);

  // Kept in the URL so Back and shared links keep the page and filters.
  const [params, setParams] = useSearchParams();
  const page = positiveInt(params.get("page")) ?? 1;
  const pageSize = positiveInt(params.get("page_size")) ?? 20;
  const filters = filtersFromParams(params);
  const filtered = hasValues(filters);
  const { data, isPending, error } = useChangeRequests(page, pageSize, filters);
  const counts = useDashboardCounts();
  const products = useProducts();

  const goTo = (
    nextPage: number,
    nextSize = pageSize,
    nextFilters: ChangeRequestFilters = filters,
  ) => setParams(queryString({ page: nextPage, page_size: nextSize, ...nextFilters }));

  return (
    <PageLayout maxWidth="lg">
      <Stack spacing={3}>
        <PageHeader
          title={heading}
          action={
            canRaise ? (
              <Button variant="contained" component={RouterLink} to="/requests/new">
                Raise a change
              </Button>
            ) : null
          }
        />

        {counts.data ? <StatusCards counts={counts.data.counts} /> : null}
        <FilterBar
          // Re-created when the URL changes (e.g. a card is chosen), so the
          // form always shows the filters in use.
          key={params.toString()}
          filters={filters}
          products={products.data ?? []}
          onApply={(next) => goTo(1, pageSize, next)}
        />

        <QueryStatus isPending={isPending} error={error} />
        {data ? (
          <Typography role="status">
            {pluralise(data.total, "change request")}
            {filtered ? " match the filters" : ""}
          </Typography>
        ) : null}
        {data && data.total === 0 ? (
          <EmptyState>
            {filtered
              ? "No change requests match the filters. Try changing or clearing them."
              : isEngineer
                ? "You have not raised any change requests yet."
                : "There are no change requests yet."}
          </EmptyState>
        ) : null}
        {data && data.total > 0 ? (
          <DataTable
            label={heading}
            columns={columnsFor(!isEngineer)}
            rows={data.items}
            rowKey={(change) => change.id}
            hover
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
