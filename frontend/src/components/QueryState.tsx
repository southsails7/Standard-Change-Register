// Shared loading and error states for pages that fetch data.
import Alert from "@mui/material/Alert";
import CircularProgress from "@mui/material/CircularProgress";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";

/** An announced loading indicator. */
export function Loading({ label = "Loading…" }: { label?: string }) {
  return (
    <Stack role="status" sx={{ alignItems: "center", py: 6 }}>
      <CircularProgress aria-hidden="true" />
      <Typography sx={{ mt: 2 }}>{label}</Typography>
    </Stack>
  );
}

/** A plain-English error for a failed request. */
export function LoadError({ error }: { error: Error | null }) {
  return (
    <Alert severity="error" role="alert">
      {error?.message ?? "Something went wrong. Please try again."}
    </Alert>
  );
}
