// Review queue (wireframe 4, US5 and US6): pending requests oldest first, and
// a decision panel for the one selected. The selection is kept in the URL
// (?id=) so the Review button on a request's page can open it directly.
import Alert from "@mui/material/Alert";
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
import { useState } from "react";
import { Link as RouterLink, useNavigate, useSearchParams } from "react-router";

import { ApiError } from "../api/client";
import type { QueueItem } from "../api/reviews";
import { ChangeSummary } from "../changeRequests/ChangeSummary";
import { useChangeRequest } from "../changeRequests/hooks";
import type { NoticeState } from "../components/NavigationNotice";
import { PageLayout } from "../components/PageLayout";
import { LoadError, Loading } from "../components/QueryState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import {
  decidedMessage,
  toDecisionInput,
  type DecisionFormValues,
} from "../reviews/decision";
import { DecisionForm } from "../reviews/DecisionForm";
import { useDecideChangeRequest, useReviewQueue } from "../reviews/hooks";
import { formatDate } from "../utils/dates";

const PAGE_SIZE = 20;

function daysLabel(days: number): string {
  if (days === 0) return "Today";
  return days === 1 ? "1 day" : `${days} days`;
}

/** Positive whole number from the query string, or null. */
function idParam(value: string | null): number | null {
  const number = Number(value);
  return Number.isInteger(number) && number > 0 ? number : null;
}

function QueueTable({
  items,
  selectedId,
  linkFor,
}: {
  items: QueueItem[];
  selectedId: number | null;
  linkFor: (id: number) => string;
}) {
  return (
    <TableContainer>
      <Table aria-label="Changes waiting for review, oldest first">
        <TableHead>
          <TableRow>
            <TableCell>Reference</TableCell>
            <TableCell>Title</TableCell>
            <TableCell>Raised by</TableCell>
            <TableCell>Waiting</TableCell>
            <TableCell>Planned date</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {items.map((item) => {
            const selected = item.id === selectedId;
            return (
              <TableRow key={item.id} hover selected={selected}>
                <TableCell>
                  <Link
                    component={RouterLink}
                    to={linkFor(item.id)}
                    aria-current={selected ? "true" : undefined}
                  >
                    {item.reference}
                  </Link>
                </TableCell>
                <TableCell>
                  {item.title}
                  {item.can_review ? null : (
                    <Typography variant="body2" color="text.secondary">
                      Raised by you
                    </Typography>
                  )}
                </TableCell>
                <TableCell>{item.requester.name}</TableCell>
                <TableCell sx={{ whiteSpace: "nowrap" }}>
                  {daysLabel(item.days_waiting)}
                </TableCell>
                <TableCell sx={{ whiteSpace: "nowrap" }}>
                  {formatDate(item.planned_date)}
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </TableContainer>
  );
}

/** The selected request and, if you may decide it, the decision form. */
function DecisionPanel({
  id,
  onDecided,
}: {
  id: number;
  onDecided: (notice: string) => void;
}) {
  const { data: change, isPending, error } = useChangeRequest(id);
  const decide = useDecideChangeRequest(id);
  const [serverErrors, setServerErrors] = useState<Record<string, string>>();

  const onDecide = (values: DecisionFormValues) => {
    setServerErrors(undefined);
    decide.mutate(toDecisionInput(values), {
      onSuccess: (result) => onDecided(decidedMessage(result)),
      onError: (failure) => {
        if (failure instanceof ApiError && failure.status === 422) {
          setServerErrors(failure.fields);
        }
      },
    });
  };
  const refusal =
    decide.error && !(decide.error instanceof ApiError && decide.error.status === 422)
      ? decide.error.message
      : null;

  return (
    <Paper
      component="section"
      aria-labelledby="decision-heading"
      sx={{ p: { xs: 2, sm: 3 } }}
    >
      {isPending ? <Loading /> : null}
      {error ? <LoadError error={error} /> : null}
      {change ? (
        <Stack spacing={3}>
          <Typography variant="h5" component="h2" id="decision-heading">
            {change.reference}: {change.title}
          </Typography>
          <ChangeSummary change={change} />
          <div>
            <Typography variant="h6" component="h3" gutterBottom>
              Description
            </Typography>
            <Typography sx={{ whiteSpace: "pre-wrap" }}>{change.description}</Typography>
          </div>
          {refusal ? (
            <Alert severity="error" role="alert">
              {refusal}
            </Alert>
          ) : null}
          {change.actions.includes("review") ? (
            // Keyed by request, so the form starts empty for each one.
            <DecisionForm
              key={change.id}
              onDecide={onDecide}
              saving={decide.isPending}
              serverErrors={serverErrors}
            />
          ) : (
            <Alert severity="info" role="status">
              {change.status === "pending_review"
                ? "You raised this request, so another reviewer must decide it."
                : "This request is no longer waiting for review."}
            </Alert>
          )}
          <Link component={RouterLink} to={`/requests/${change.id}`}>
            Open the full change request
          </Link>
        </Stack>
      ) : null}
    </Paper>
  );
}

export function ReviewQueuePage() {
  useDocumentTitle("Review queue");
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const page = idParam(params.get("page")) ?? 1;
  const selectedId = idParam(params.get("id"));
  const { data, isPending, isError, error } = useReviewQueue(page, PAGE_SIZE);

  const linkFor = (id: number) => `/review?page=${page}&id=${id}`;
  // Close the panel and announce the decision (US10).
  const onDecided = (notice: string) => {
    const state: NoticeState = { notice };
    navigate(`/review?page=${page}`, { replace: true, state });
  };

  return (
    <PageLayout maxWidth="lg">
      <Stack spacing={3}>
        <div>
          <Typography variant="h4" component="h1" gutterBottom>
            Review queue
          </Typography>
          <Typography>
            High-risk changes waiting for a security review, oldest first. Choose a
            reference to review it.
          </Typography>
        </div>

        {isPending ? <Loading /> : null}
        {isError ? <LoadError error={error} /> : null}
        {data && data.total === 0 ? (
          <Paper sx={{ p: 3 }}>
            <Typography>There are no changes waiting for review.</Typography>
          </Paper>
        ) : null}
        <Stack
          direction={{ xs: "column", lg: "row" }}
          spacing={3}
          sx={{ alignItems: "flex-start" }}
        >
          {data && data.total > 0 ? (
            <Paper sx={{ flex: 3, minWidth: 0, width: "100%" }}>
              <QueueTable items={data.items} selectedId={selectedId} linkFor={linkFor} />
              <TablePagination
                component="div"
                count={data.total}
                page={data.page - 1}
                rowsPerPage={data.page_size}
                rowsPerPageOptions={[PAGE_SIZE]}
                onPageChange={(_, zeroBased) => navigate(`/review?page=${zeroBased + 1}`)}
              />
            </Paper>
          ) : null}
          {selectedId ? (
            <Stack sx={{ flex: 2, minWidth: 0, width: "100%" }}>
              <DecisionPanel key={selectedId} id={selectedId} onDecided={onDecided} />
            </Stack>
          ) : null}
        </Stack>
      </Stack>
    </PageLayout>
  );
}
