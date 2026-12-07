import Alert from "@mui/material/Alert";
import Link from "@mui/material/Link";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useState } from "react";
import { Link as RouterLink, useNavigate, useSearchParams } from "react-router";

import { ApiError } from "../api/client";
import type { QueueItem } from "../api/reviews";
import { ChangeSummary } from "../changeRequests/ChangeSummary";
import { useChangeRequest } from "../changeRequests/hooks";
import { DataTable, type Column } from "../components/DataTable";
import type { NoticeState } from "../components/NavigationNotice";
import { PageHeader } from "../components/PageHeader";
import { PageLayout } from "../components/PageLayout";
import { EmptyState, QueryStatus } from "../components/QueryState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import {
  decidedMessage,
  toDecisionInput,
  type DecisionFormValues,
} from "../reviews/decision";
import { DecisionForm } from "../reviews/DecisionForm";
import { useDecideChangeRequest, useReviewQueue } from "../reviews/hooks";
import { formatDate } from "../utils/dates";
import { pluralise, positiveInt } from "../utils/numbers";

const PAGE_SIZE = 20;

function daysLabel(days: number): string {
  return days === 0 ? "Today" : pluralise(days, "day");
}

function queueColumns(
  selectedId: number | null,
  linkFor: (id: number) => string,
): Column<QueueItem>[] {
  return [
    {
      header: "Reference",
      render: (item) => (
        <Link
          component={RouterLink}
          to={linkFor(item.id)}
          aria-current={item.id === selectedId ? "true" : undefined}
        >
          {item.reference}
        </Link>
      ),
    },
    {
      header: "Title",
      render: (item) => (
        <>
          {item.title}
          {item.can_review ? null : (
            <Typography variant="body2" color="text.secondary">
              Raised by you
            </Typography>
          )}
        </>
      ),
    },
    { header: "Raised by", render: (item) => item.requester.name },
    { header: "Waiting", render: (item) => daysLabel(item.days_waiting), nowrap: true },
    {
      header: "Planned date",
      render: (item) => formatDate(item.planned_date),
      nowrap: true,
    },
  ];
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
      <QueryStatus isPending={isPending} error={error} />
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
  const page = positiveInt(params.get("page")) ?? 1;
  const selectedId = positiveInt(params.get("id"));
  const { data, isPending, error } = useReviewQueue(page, PAGE_SIZE);

  const linkFor = (id: number) => `/review?page=${page}&id=${id}`;
  // Close the panel and announce the decision (US10).
  const onDecided = (notice: string) => {
    const state: NoticeState = { notice };
    navigate(`/review?page=${page}`, { replace: true, state });
  };

  return (
    <PageLayout maxWidth="lg">
      <Stack spacing={3}>
        <PageHeader
          title="Review queue"
          intro="High-risk changes waiting for a security review, oldest first. Choose a reference to review it."
        />

        <QueryStatus isPending={isPending} error={error} />
        {data && data.total === 0 ? (
          <EmptyState>There are no changes waiting for review.</EmptyState>
        ) : null}
        <Stack
          direction={{ xs: "column", lg: "row" }}
          spacing={3}
          sx={{ alignItems: "flex-start" }}
        >
          {data && data.total > 0 ? (
            <DataTable
              label="Changes waiting for review, oldest first"
              columns={queueColumns(selectedId, linkFor)}
              rows={data.items}
              rowKey={(item) => item.id}
              isSelected={(item) => item.id === selectedId}
              hover
              paging={{
                total: data.total,
                page: data.page,
                pageSize: data.page_size,
                pageSizes: [PAGE_SIZE],
                onPageChange: (next) => navigate(`/review?page=${next}`),
              }}
              sx={{ flex: 3, minWidth: 0, width: "100%" }}
            />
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
