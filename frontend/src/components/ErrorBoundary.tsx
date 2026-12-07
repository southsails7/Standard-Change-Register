// Catches errors thrown while rendering any page (US10: a custom error page,
// never a blank screen). Deliberately self-contained, without the app bar or
// data hooks, so it still works if one of those is what failed.
import Button from "@mui/material/Button";
import Container from "@mui/material/Container";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { Component, type ErrorInfo, type ReactNode } from "react";

import { APP_NAME } from "../hooks/useDocumentTitle";

interface ErrorBoundaryState {
  failed: boolean;
}

export class ErrorBoundary extends Component<
  { children: ReactNode },
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = { failed: false };

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    document.title = `Sorry, there is a problem with the service - ${APP_NAME}`;
    // Details go to the browser console only; nothing is shown to the user
    // that could expose internals.
    console.error("Unhandled error while rendering", error, info.componentStack);
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <Container component="main" maxWidth="sm" sx={{ py: 8 }}>
        <Stack spacing={3} role="alert">
          <Typography variant="h4" component="h1">
            Sorry, there is a problem with the service
          </Typography>
          <Typography>
            Something went wrong while showing this page. Your changes may not have been
            saved. Try again, and if it keeps happening contact the Standard Change
            Register team through the IT service desk.
          </Typography>
          <div>
            {/* A full page load, so the app starts again from a clean state. */}
            <Button variant="contained" href="/requests">
              Go to change requests
            </Button>
          </div>
        </Stack>
      </Container>
    );
  }
}
