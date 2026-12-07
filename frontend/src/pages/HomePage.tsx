// Signed-in landing page. Replaced by the "My change requests" dashboard and
// the role-specific pages in later phases.
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";

import { ROLE_LABELS } from "../auth/roles";
import { useCurrentUser } from "../auth/useAuth";
import { PageLayout } from "../components/PageLayout";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

/** Welcome page shown at `/` to signed-in users. */
export function HomePage() {
  useDocumentTitle("Home");
  const { data: user } = useCurrentUser();
  return (
    <PageLayout>
      <Paper sx={{ p: 4 }}>
        <Stack spacing={2}>
          <Typography variant="h4" component="h1">
            Welcome, {user?.name}
          </Typography>
          <Typography>
            You are signed in as {user ? ROLE_LABELS[user.role] : ""}. Raise change
            requests, have low-risk changes approved automatically against the standard
            change catalogue, and send everything else to a security reviewer.
          </Typography>
        </Stack>
      </Paper>
    </PageLayout>
  );
}
