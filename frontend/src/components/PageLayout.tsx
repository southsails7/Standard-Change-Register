// Minimal page frame (app bar + main landmark). Phase 6 replaces this with the
// full layout from the wireframes (navigation drawer, role chip, sign out).
import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import Container from "@mui/material/Container";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import type { ReactNode } from "react";

import { APP_NAME } from "../hooks/useDocumentTitle";

interface PageLayoutProps {
  children: ReactNode;
}

/** Wraps a page in the app bar and a `<main>` landmark. */
export function PageLayout({ children }: PageLayoutProps) {
  return (
    <>
      <AppBar position="static" component="header">
        <Toolbar>
          <Typography variant="h6" component="p" sx={{ fontWeight: 600 }}>
            {APP_NAME}
          </Typography>
        </Toolbar>
      </AppBar>
      <Box component="main" id="main-content" sx={{ py: 4 }}>
        <Container maxWidth="md">{children}</Container>
      </Box>
    </>
  );
}
