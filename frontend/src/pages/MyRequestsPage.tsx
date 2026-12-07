// "My change requests" (wireframe 2, US4). Engineers see their own requests;
// reviewers and admins see everyone's. Engineers and reviewers can raise one. Phase 5 adds the status count cards
// and the filter bar.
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
import { useChangeRequests } from "../changeRequests/hooks";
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

  // The page is kept in the URL so Back and shared links keep the position.
  const [params, setParams] = useSearchParams();
  const page = positiveInt(params.get("page"), 1);
  const pageSize = positiveInt(params.get("page_size"), 20);
  const { data, isPending, isError, error } = useChangeRequests(page, pageSize);

  const goTo = (nextPage: number, nextSize = pageSize) =>
    setParams({ page: String(nextPage), page_size: String(nextSize) });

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

        {isPending ? <Loading /> : null}
        {isError ? <LoadError error={error} /> : null}
        {data && data.total === 0 ? (
          <Paper sx={{ p: 3 }}>
            <Typography>
              {isEngineer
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
