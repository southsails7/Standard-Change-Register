// One change request: its details, reviews and the actions the server says
// the signed-in user may take (Edit, Submit, Mark as implemented, Review).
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
import { ChangeSummary } from "../changeRequests/ChangeSummary";
import {
  useChangeRequest,
  useImplementChangeRequest,
  useSubmitChangeRequest,
} from "../changeRequests/hooks";
import { implementedMessage, submittedMessage } from "../changeRequests/messages";
import type { NoticeState } from "../components/NavigationNotice";
import { PageLayout } from "../components/PageLayout";
import { LoadError, Loading } from "../components/QueryState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { formatDateTime } from "../utils/dates";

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
        {change.actions.includes("review") ? (
          <Button
            variant="contained"
            component={RouterLink}
            to={`/review?id=${change.id}`}
          >
            Review this change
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
                <ChangeSummary change={change} />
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
