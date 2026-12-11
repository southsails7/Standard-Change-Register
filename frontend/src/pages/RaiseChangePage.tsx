import Alert from "@mui/material/Alert";
import Link from "@mui/material/Link";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { Link as RouterLink } from "react-router";

import { useCurrentUser } from "../auth/useAuth";
import { ChangeRequestForm } from "../changeRequests/ChangeRequestForm";
import { draftKey, EMPTY_FORM } from "../changeRequests/formValues";
import {
  useCreateChangeRequest,
  useProducts,
  useStandardChanges,
} from "../changeRequests/hooks";
import { useSaveFlow } from "../changeRequests/useSaveFlow";
import { PageLayout } from "../components/PageLayout";
import { LoadError, Loading } from "../components/QueryState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

export function RaiseChangePage() {
  useDocumentTitle("Raise a change");
  const products = useProducts();
  const standardChanges = useStandardChanges();
  const { data: user } = useCurrentUser();
  const create = useCreateChangeRequest();
  const draft = user ? { key: draftKey(user.id), version: null } : undefined;
  const flow = useSaveFlow(create.mutateAsync, create.isPending, draft?.key);

  const loadError = products.error ?? standardChanges.error;
  return (
    <PageLayout>
      <Stack spacing={3}>
        <Link component={RouterLink} to="/requests">
          Back to change requests
        </Link>
        <Typography variant="h4" component="h1">
          Raise a change
        </Typography>
        {flow.errorMessage ? (
          <Alert severity="error" role="alert">
            {flow.errorMessage}
          </Alert>
        ) : null}
        {loadError ? <LoadError error={loadError} /> : null}
        {products.data && standardChanges.data ? (
          <Paper sx={{ p: { xs: 2, sm: 4 } }}>
            <ChangeRequestForm
              initialValues={EMPTY_FORM}
              products={products.data}
              standardChanges={standardChanges.data}
              onSave={flow.save}
              saving={flow.saving}
              serverErrors={flow.serverErrors}
              draft={draft}
            />
          </Paper>
        ) : loadError ? null : (
          <Loading />
        )}
      </Stack>
    </PageLayout>
  );
}
