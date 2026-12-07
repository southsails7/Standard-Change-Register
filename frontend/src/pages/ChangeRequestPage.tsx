// One change request: its details, reviews and the actions the server says
// the signed-in user may take (Edit, Submit, Mark as implemented).
import Alert from "@mui/material/Alert";
import Button from "@mui/material/Button";
import Divider from "@mui/material/Divider";
import Link from "@mui/material/Link";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useState } from "react";
import { Link as RouterLink, useNavigate } from "react-router";

import type { ChangeRequestDetail } from "../api/changeRequests";
import {
  useChangeRequest,
  useImplementChangeRequest,
  useSubmitChangeRequest,
} from "../changeRequests/hooks";
import { implementedMessage, submittedMessage } from "../changeRequests/messages";
import { riskLabel } from "../changeRequests/statuses";
import type { NoticeState } from "../components/NavigationNotice";
import { PageLayout } from "../components/PageLayout";
import { LoadError, Loading } from "../components/QueryState";
import { StatusChip } from "../components/StatusChip";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { formatDate, formatDateTime } from "../utils/dates";

/** A labelled value in the summary list. */
function SummaryRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <Stack direction={{ xs: "column", sm: "row" }} spacing={{ xs: 0, sm: 2 }}>
      <Typography component="dt" sx={{ fontWeight: 600, minWidth: 180 }}>
        {label}
      </Typography>
      <Typography component="dd" sx={{ m: 0 }}>
        {children}
      </Typography>
    </Stack>
  );
}

function Summary({ change }: { change: ChangeRequestDetail }) {
  const typeOfChange = change.standard_change
    ? `${change.standard_change.code} ${change.standard_change.title}`
    : "Something else";
  return (
    <Stack component="dl" spacing={1.5} sx={{ m: 0 }}>
      <SummaryRow label="Status">
        <StatusChip status={change.status} />
      </SummaryRow>
      <SummaryRow label="Product">{change.product.name}</SummaryRow>
      <SummaryRow label="Planned date">{formatDate(change.planned_date)}</SummaryRow>
      <SummaryRow label="Type of change">{typeOfChange}</SummaryRow>
      <SummaryRow label="Risk">{riskLabel(change.risk_level)}</SummaryRow>
      <SummaryRow label="Raised by">{change.requester.name}</SummaryRow>
      <SummaryRow label="Created">{formatDateTime(change.created_at)}</SummaryRow>
      <SummaryRow label="Last updated">{formatDateTime(change.updated_at)}</SummaryRow>
    </Stack>
  );
}

function Reviews({ change }: { change: ChangeRequestDetail }) {
  if (change.reviews.length === 0) {
    return null;
  }
  return (
    <Paper sx={{ p: { xs: 2, sm: 4 } }}>
      <Typography variant="h5" component="h2" gutterBottom>
        Security review
      </Typography>
      <Stack spacing={2} divider={<Divider />}>
        {change.reviews.map((review) => (
          <div key={review.id}>
            <Typography sx={{ fontWeight: 600 }}>
              {review.decision === "approved" ? "Approved" : "Rejected"} by{" "}
              {review.reviewer.name} on {formatDateTime(review.decided_at)}
            </Typography>
            <Typography sx={{ whiteSpace: "pre-wrap" }}>
              {review.comment ?? "No comment."}
            </Typography>
          </div>
        ))}
      </Stack>
    </Paper>
  );
}

function Actions({ change }: { change: ChangeRequestDetail }) {
  const navigate = useNavigate();
  const submit = useSubmitChangeRequest();
  const implement = useImplementChangeRequest();
  const [error, setError] = useState<string | null>(null);
  const busy = submit.isPending || implement.isPending;

  // Re-open this page with a confirmation, so it is announced (US10).
  const confirm = (notice: string) => {
    const state: NoticeState = { notice };
    navigate(`/requests/${change.id}`, { replace: true, state });
  };
  const onError = (failure: Error) => setError(failure.message);

  if (change.actions.length === 0) {
    return null;
  }
  return (
    <Stack spacing={2}>
      {error ? (
        <Alert severity="error" role="alert">
          {error}
        </Alert>
      ) : null}
      <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
        {change.actions.includes("submit") ? (
          <Button
            variant="contained"
            disabled={busy}
            onClick={() =>
              submit.mutate(change.id, {
                onSuccess: (result) => confirm(submittedMessage(result)),
                onError,
              })
            }
          >
            Submit
          </Button>
        ) : null}
        {change.actions.includes("edit") ? (
          <Button
            variant="outlined"
            component={RouterLink}
            to={`/requests/${change.id}/edit`}
          >
            Edit
          </Button>
        ) : null}
        {change.actions.includes("implement") ? (
          <Button
            variant="contained"
            disabled={busy}
            onClick={() =>
              implement.mutate(change.id, {
                onSuccess: (result) => confirm(implementedMessage(result)),
                onError,
              })
            }
          >
            Mark as implemented
          </Button>
        ) : null}
      </Stack>
    </Stack>
  );
}

export function ChangeRequestPage({ id }: { id: number }) {
  const { data: change, isPending, error } = useChangeRequest(id);
  useDocumentTitle(change ? change.reference : "Change request");

  return (
    <PageLayout>
      <Stack spacing={3}>
        <Link component={RouterLink} to="/requests">
          Back to change requests
        </Link>
        {isPending ? <Loading /> : null}
        {error ? <LoadError error={error} /> : null}
        {change ? (
          <>
            <Typography variant="h4" component="h1">
              {change.reference}: {change.title}
            </Typography>
            <Paper sx={{ p: { xs: 2, sm: 4 } }}>
              <Stack spacing={3}>
                <Summary change={change} />
                <div>
                  <Typography variant="h5" component="h2" gutterBottom>
                    Description
                  </Typography>
                  <Typography sx={{ whiteSpace: "pre-wrap" }}>
                    {change.description}
                  </Typography>
                </div>
                <Actions change={change} />
              </Stack>
            </Paper>
            <Reviews change={change} />
          </>
        ) : null}
      </Stack>
    </PageLayout>
  );
}
