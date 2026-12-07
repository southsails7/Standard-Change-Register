// Page frame: skip link, app bar (with navigation, role chip, initials and
// Sign out when signed in) and the <main> landmark. Phase 6 replaces the
// navigation links with the drawer from the wireframes.
import AppBar from "@mui/material/AppBar";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Container from "@mui/material/Container";
import Link from "@mui/material/Link";
import Stack from "@mui/material/Stack";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import type { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router";

import type { CurrentUser } from "../api/auth";
import { initials, ROLE_LABELS } from "../auth/roles";
import { useCurrentUser, useLogout } from "../auth/useAuth";
import { APP_NAME } from "../hooks/useDocumentTitle";
import { NavigationNotice, type NoticeState } from "./NavigationNotice";

interface PageLayoutProps {
  children: ReactNode;
  maxWidth?: "sm" | "md" | "lg";
}

/** Links to the pages the user's role can use (aria-current marks the page). */
function MainNavigation({ user }: { user: CurrentUser }) {
  const links = [{ to: "/requests", label: "Change requests" }];
  if (user.role === "reviewer") {
    links.push({ to: "/review", label: "Review queue" });
  }
  if (user.role === "admin") {
    links.push(
      { to: "/admin/products", label: "Products" },
      { to: "/admin/catalogue", label: "Catalogue" },
      { to: "/admin/audit", label: "Audit log" },
    );
  } else {
    links.push({ to: "/catalogue", label: "Catalogue" });
  }
  return (
    <Stack component="nav" aria-label="Main" direction="row" spacing={1}>
      {links.map((link) => (
        <Button
          key={link.to}
          component={NavLink}
          to={link.to}
          color="inherit"
          sx={{
            textDecoration: "none",
            "&.active, &[aria-current='page']": {
              textDecoration: "underline",
              textUnderlineOffset: "6px",
              textDecorationThickness: "2px",
            },
          }}
        >
          {link.label}
        </Button>
      ))}
    </Stack>
  );
}

/** The signed-in user's role, initials and a Sign out button. */
function UserControls({ user }: { user: CurrentUser }) {
  const navigate = useNavigate();
  const logout = useLogout();

  const signOut = () => {
    logout.mutate(undefined, {
      onSettled: () => {
        const state: NoticeState = { notice: "You have signed out." };
        navigate("/login", { replace: true, state });
      },
    });
  };

  return (
    <Stack direction="row" spacing={2} sx={{ alignItems: "center" }}>
      <Chip
        label={ROLE_LABELS[user.role]}
        variant="outlined"
        sx={{ color: "inherit", borderColor: "currentColor" }}
      />
      <Avatar
        sx={{ bgcolor: "primary.dark", width: 40, height: 40 }}
        role="img"
        aria-label={`Signed in as ${user.name}`}
        title={user.name}
      >
        {initials(user.name)}
      </Avatar>
      <Button color="inherit" onClick={signOut} disabled={logout.isPending}>
        Sign out
      </Button>
    </Stack>
  );
}

/** Wraps a page in the skip link, app bar and a `<main>` landmark. */
export function PageLayout({ children, maxWidth = "md" }: PageLayoutProps) {
  const { data: user } = useCurrentUser();
  return (
    <>
      <Link
        href="#main-content"
        sx={{
          position: "absolute",
          left: 8,
          top: -48,
          zIndex: 2000,
          p: 1,
          bgcolor: "background.paper",
          "&:focus": { top: 8 },
        }}
      >
        Skip to main content
      </Link>
      <AppBar position="static" component="header">
        <Toolbar sx={{ gap: 2, flexWrap: "wrap", py: 1 }}>
          <Typography variant="h6" component="p" sx={{ fontWeight: 600, flexGrow: 1 }}>
            {APP_NAME}
          </Typography>
          {user ? <MainNavigation user={user} /> : null}
          {user ? <UserControls user={user} /> : null}
        </Toolbar>
      </AppBar>
      <NavigationNotice />
      <Box component="main" id="main-content" tabIndex={-1} sx={{ py: 4 }}>
        <Container maxWidth={maxWidth}>{children}</Container>
      </Box>
    </>
  );
}
