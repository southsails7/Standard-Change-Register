import Alert from "@mui/material/Alert";
import CircularProgress from "@mui/material/CircularProgress";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import type { ReactNode } from "react";

export function Loading({ label = "Loading…" }: { label?: string }) {
  return (
    <Stack role="status" sx={{ alignItems: "center", py: 6 }}>
      <CircularProgress aria-hidden="true" />
      <Typography sx={{ mt: 2 }}>{label}</Typography>
    </Stack>
  );
}

export function LoadError({ error }: { error: Error | null }) {
  return (
    <Alert severity="error" role="alert">
      {error?.message ?? "Something went wrong. Please try again."}
    </Alert>
  );
}

/** Loading and error feedback for one query. */
export function QueryStatus({
  isPending,
  error,
}: {
  isPending: boolean;
  error: Error | null;
}) {
  if (isPending) return <Loading />;
  return error ? <LoadError error={error} /> : null;
}

export function EmptyState({ children }: { children: ReactNode }) {
  return (
    <Paper sx={{ p: 3 }}>
      <Typography>{children}</Typography>
    </Paper>
  );
}
