// Route guard: only signed-in users (optionally with given roles) may pass.
import Alert from "@mui/material/Alert";
import CircularProgress from "@mui/material/CircularProgress";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router";

import type { Role } from "../api/auth";
import { useCurrentUser } from "../auth/useAuth";
import { PageLayout } from "../components/PageLayout";

interface RequireAuthProps {
  children: ReactNode;
  /** Roles allowed to see the page; omit to allow any signed-in user. */
  roles?: Role[];
}

/** Redirects anonymous visitors to /login (remembering where they were
 *  going) and shows a permission message for the wrong role. The server
 *  enforces the same rules; this guard is for usability only. */
export function RequireAuth({ children, roles }: RequireAuthProps) {
  const location = useLocation();
  const { data: user, isPending, isError } = useCurrentUser();

  if (isPending) {
    return (
      <Stack sx={{ alignItems: "center", mt: 8 }} role="status">
        <CircularProgress aria-hidden="true" />
        <Typography sx={{ mt: 2 }}>Loading…</Typography>
      </Stack>
    );
  }
  if (isError) {
    return (
      <PageLayout>
        <Alert severity="error" role="alert">
          The service is unavailable. Please try again later.
        </Alert>
      </PageLayout>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }
  if (roles && !roles.includes(user.role)) {
    return (
      <PageLayout>
        <Typography variant="h4" component="h1" gutterBottom>
          You do not have permission to view this page
        </Typography>
        <Typography>This page is not available for your role.</Typography>
      </PageLayout>
    );
  }
  return <>{children}</>;
}
