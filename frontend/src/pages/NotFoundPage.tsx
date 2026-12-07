// Custom "Page not found" page for unknown front-end routes (US10).
import Link from "@mui/material/Link";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { Link as RouterLink } from "react-router";

import { PageLayout } from "../components/PageLayout";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

/** Shown for any path that does not match a route. */
export function NotFoundPage() {
  useDocumentTitle("Page not found");
  return (
    <PageLayout>
      <Paper sx={{ p: 4 }}>
        <Stack spacing={2}>
          <Typography variant="h4" component="h1">
            Page not found
          </Typography>
          <Typography>
            If you typed the web address, check it is correct. If you pasted it, check you
            copied the entire address.
          </Typography>
          <Link component={RouterLink} to="/">
            Go to the home page
          </Link>
        </Stack>
      </Paper>
    </PageLayout>
  );
}
