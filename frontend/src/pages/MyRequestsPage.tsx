// "My change requests" dashboard (wireframe 2, US4, US8): status count cards,
// a filter bar and the paged table. Engineers see their own requests;
// reviewers and admins see everyone's. Engineers and reviewers can raise one.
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
import Typography from "@mui/material/Typography";
import { Link as RouterLink, useSearchParams } from "react-router";

import { CAN_RAISE } from "../auth/roles";
import { useCurrentUser } from "../auth/useAuth";
import { FilterBar } from "../changeRequests/FilterBar";
import {
  filtersFromParams,
  hasFilters,
  paramsFromFilters,
} from "../changeRequests/filters";
import {
  useChangeRequests,
  useDashboardCounts,
  useProducts,
} from "../changeRequests/hooks";
import { StatusCards } from "../changeRequests/StatusCards";
import { PageLayout } from "../components/PageLayout";
import { LoadError, Loading } from "../components/QueryState";
import { StatusChip } from "../components/StatusChip";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { formatDate } from "../utils/dates";

const PAGE_SIZES = [10, 20, 50];

/** Reads a positive whole number from the query string. */
function positiveInt(value: string | null, fallback: number): number {
  const number = Number(value);
  return Number.isInteger(number) && number > 0 ? number : fallback;
}

export function MyRequestsPage() {
  const { data: user } = useCurrentUser();
  const isEngineer = user?.role === "engineer";
  const canRaise = user ? CAN_RAISE.includes(user.role) : false;
  const heading = isEngineer ? "My change requests" : "All change requests";
  useDocumentTitle(heading);

  // The page and filters are kept in the URL so Back and shared links keep them.
  const [params, setParams] = useSearchParams();
  const page = positiveInt(params.get("page"), 1);
  const pageSize = positiveInt(params.get("page_size"), 20);
  const filters = filtersFromParams(params);
  const filtered = hasFilters(filters);
  const { data, isPending, isError, error } = useChangeRequests(page, pageSize, filters);
  const counts = useDashboardCounts();
  const products = useProducts();

  const goTo = (nextPage: number, nextSize = pageSize) =>
    setParams({ ...paramsFromFilters(filters, nextSize), page: String(nextPage) });

  return (
    <PageLayout maxWidth="lg">
      <Stack spacing={3}>
        <Stack
          direction={{ xs: "column", sm: "row" }}
          spacing={2}
          sx={{ justifyContent: "space-between", alignItems: { sm: "center" } }}
        >
          <Typography variant="h4" component="h1">
            {heading}
          </Typography>
          {canRaise ? (
            <Button variant="contained" component={RouterLink} to="/requests/new">
              Raise a change
            </Button>
          ) : null}
        </Stack>

        {counts.data ? <StatusCards counts={counts.data.counts} /> : null}
        <FilterBar
          // Re-created when the URL changes (e.g. a card is chosen), so the
          // form always shows the filters in use.
          key={params.toString()}
          filters={filters}
          products={products.data ?? []}
          onApply={(next) => setParams(paramsFromFilters(next, pageSize))}
        />

        {isPending ? <Loading /> : null}
        {isError ? <LoadError error={error} /> : null}
        {data ? (
          <Typography role="status">
            {data.total === 1 ? "1 change request" : `${data.total} change requests`}
            {filtered ? " match the filters" : ""}
          </Typography>
        ) : null}
        {data && data.total === 0 ? (
          <Paper sx={{ p: 3 }}>
            <Typography>
              {filtered
                ? "No change requests match the filters. Try changing or clearing them."
                : isEngineer
                  ? "You have not raised any change requests yet."
                  : "There are no change requests yet."}
            </Typography>
          </Paper>
        ) : null}
        {data && data.total > 0 ? (
          <Paper>
            {/* Tables may scroll sideways on small screens (WCAG 1.4.10). */}
            <TableContainer>
              <Table aria-label={heading}>
                <TableHead>
                  <TableRow>
                    <TableCell>Reference</TableCell>
                    <TableCell>Title</TableCell>
                    <TableCell>Product</TableCell>
                    {isEngineer ? null : <TableCell>Raised by</TableCell>}
                    <TableCell>Planned date</TableCell>
                    <TableCell>Status</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {data.items.map((change) => (
                    <TableRow key={change.id} hover>
                      <TableCell>
                        <Link component={RouterLink} to={`/requests/${change.id}`}>
                          {change.reference}
                        </Link>
                      </TableCell>
                      <TableCell>{change.title}</TableCell>
                      <TableCell>{change.product.name}</TableCell>
                      {isEngineer ? null : <TableCell>{change.requester.name}</TableCell>}
                      <TableCell sx={{ whiteSpace: "nowrap" }}>
                        {formatDate(change.planned_date)}
                      </TableCell>
                      <TableCell>
                        <StatusChip status={change.status} />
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
              onPageChange={(_, zeroBased) => goTo(zeroBased + 1)}
              onRowsPerPageChange={(event) => goTo(1, Number(event.target.value))}
              labelRowsPerPage="Rows per page"
            />
          </Paper>
        ) : null}
      </Stack>
    </PageLayout>
  );
}
