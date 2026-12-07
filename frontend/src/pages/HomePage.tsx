// Phase 1 "hello world" page: proves the SPA is served and can reach the API.
import Alert from "@mui/material/Alert";
import CircularProgress from "@mui/material/CircularProgress";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useQuery } from "@tanstack/react-query";

import { fetchHealth } from "../api/health";
import { PageLayout } from "../components/PageLayout";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

/** Shows the API health status in an announced (live region) message. */
function HealthStatus() {
  const { data, isPending, isError } = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
  });

  if (isPending) {
    return (
      <Stack direction="row" spacing={2} sx={{ alignItems: "center" }} role="status">
        <CircularProgress size={24} aria-hidden="true" />
        <Typography>Checking the service…</Typography>
      </Stack>
    );
  }
  if (isError || data.status !== "ok") {
    return (
      <Alert severity="error" role="alert">
        The service is unavailable. Please try again later.
      </Alert>
    );
  }
  return (
    <Alert severity="success" role="status">
      The service is running (version {data.version}).
    </Alert>
  );
}

/** Landing page shown at `/` until the real dashboard exists. */
export function HomePage() {
  useDocumentTitle("Home");
  return (
    <PageLayout>
      <Paper sx={{ p: 4 }}>
        <Stack spacing={3}>
          <Typography variant="h4" component="h1">
            Hello from the Standard Change Register
          </Typography>
          <Typography>
            Raise change requests, have low-risk changes approved automatically against
            the standard change catalogue, and send everything else to a security
            reviewer.
          </Typography>
          <HealthStatus />
        </Stack>
      </Paper>
    </PageLayout>
  );
}
