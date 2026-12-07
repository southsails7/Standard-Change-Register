// Edit a draft or rejected request (rule 2). Saving a rejected request
// returns it to draft on the server, ready to resubmit.
import Alert from "@mui/material/Alert";
import Link from "@mui/material/Link";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { Link as RouterLink } from "react-router";

import { ChangeRequestForm } from "../changeRequests/ChangeRequestForm";
import { valuesFromDetail } from "../changeRequests/formValues";
import {
  useChangeRequest,
  useProducts,
  useStandardChanges,
  useUpdateChangeRequest,
} from "../changeRequests/hooks";
import { useSaveFlow } from "../changeRequests/useSaveFlow";
import { PageLayout } from "../components/PageLayout";
import { LoadError, Loading } from "../components/QueryState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

export function EditChangePage({ id }: { id: number }) {
  useDocumentTitle("Edit change request");
  const change = useChangeRequest(id);
  const products = useProducts();
  const standardChanges = useStandardChanges();
  const update = useUpdateChangeRequest(id);
  const flow = useSaveFlow(update.mutateAsync, update.isPending);

  const loadError = change.error ?? products.error ?? standardChanges.error;
  const ready = change.data && products.data && standardChanges.data;

  return (
    <PageLayout>
      <Stack spacing={3}>
        <Link component={RouterLink} to={`/requests/${id}`}>
          Back to the change request
        </Link>
        <Typography variant="h4" component="h1">
          Edit {change.data?.reference ?? "change request"}
        </Typography>
        {change.data?.status === "rejected" ? (
          <Alert severity="info">
            Saving your changes returns this request to draft, so you can submit it again.
          </Alert>
        ) : null}
        {flow.errorMessage ? (
          <Alert severity="error" role="alert">
            {flow.errorMessage}
          </Alert>
        ) : null}
        {loadError ? <LoadError error={loadError} /> : null}
        {ready && !change.data.actions.includes("edit") ? (
          <Alert severity="warning" role="alert">
            {change.data.reference} can no longer be edited. Only draft and rejected
            requests can be edited.
          </Alert>
        ) : null}
        {ready && change.data.actions.includes("edit") ? (
          <Paper sx={{ p: { xs: 2, sm: 4 } }}>
            <ChangeRequestForm
              initialValues={valuesFromDetail(change.data, standardChanges.data)}
              products={products.data}
              standardChanges={standardChanges.data}
              onSave={flow.save}
              saving={flow.saving}
              serverErrors={flow.serverErrors}
            />
          </Paper>
        ) : null}
        {!ready && !loadError ? <Loading /> : null}
      </Stack>
    </PageLayout>
  );
}
