// Page frame (wireframes 2-5): skip link, app bar (app name, dark mode switch,
// role chip, initials, Sign out), a left navigation drawer for signed-in users,
// the <main> landmark and a footer with the accessibility statement link.
// On small screens the drawer collapses behind a Menu button.
import AppBar from "@mui/material/AppBar";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Container from "@mui/material/Container";
import Divider from "@mui/material/Divider";
import Drawer from "@mui/material/Drawer";
import Link from "@mui/material/Link";
import List from "@mui/material/List";
import ListItemButton from "@mui/material/ListItemButton";
import ListItemText from "@mui/material/ListItemText";
import Stack from "@mui/material/Stack";
import { useTheme } from "@mui/material/styles";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import { useState, type ReactNode } from "react";
import { Link as RouterLink, NavLink, useNavigate } from "react-router";

import type { CurrentUser } from "../api/auth";
import { initials, ROLE_LABELS } from "../auth/roles";
import { useCurrentUser, useLogout } from "../auth/useAuth";
import { APP_NAME } from "../hooks/useDocumentTitle";
import { PALETTES } from "../theme/theme";
import { ColorModeToggle } from "./ColorModeToggle";
import { MenuIcon } from "./icons";
import { NavigationNotice, type NoticeState } from "./NavigationNotice";
import { NAV_ITEMS } from "./navigation";

const DRAWER_WIDTH = 260;

interface PageLayoutProps {
  children: ReactNode;
  maxWidth?: "sm" | "md" | "lg";
}

/** The role's links. The current page is marked with aria-current="page",
 *  bold text and a bar, not colour alone. */
function MainNavigation({
  user,
  onNavigate,
}: {
  user: CurrentUser;
  onNavigate?: () => void;
}) {
  const colours = PALETTES[useTheme().palette.mode];
  return (
    <Box component="nav" aria-label="Main">
      <List sx={{ py: 1 }}>
        {NAV_ITEMS[user.role].map((item) => (
          <li key={item.to}>
            <ListItemButton
              component={NavLink}
              to={item.to}
              end
              onClick={onNavigate}
              sx={{
                minHeight: 48,
                px: 3,
                borderRight: "4px solid transparent",
                "&[aria-current='page']": {
                  bgcolor: colours.selectedBackground,
                  color: colours.selectedText,
                  borderRightColor: colours.selectedText,
                  fontWeight: 600,
                },
                "&[aria-current='page']:hover": { bgcolor: colours.selectedBackground },
              }}
            >
              <ListItemText
                primary={item.label}
                slotProps={{ primary: { sx: { fontWeight: "inherit" } } }}
              />
            </ListItemButton>
          </li>
        ))}
      </List>
    </Box>
  );
}

/** The signed-in user's role, initials and a Sign out button. */
function UserControls({ user }: { user: CurrentUser }) {
  const navigate = useNavigate();
  const logout = useLogout();
  const colours = PALETTES[useTheme().palette.mode];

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
        sx={{ bgcolor: colours.avatar, color: colours.avatarText, width: 40, height: 40 }}
        role="img"
        aria-label={`Signed in as ${user.name}`}
        title={user.name}
      >
        {initials(user.name)}
      </Avatar>
      <Button
        color="inherit"
        onClick={signOut}
        disabled={logout.isPending}
        sx={{ minHeight: 44 }}
      >
        Sign out
      </Button>
    </Stack>
  );
}

/** Wraps a page in the skip link, app bar, drawer, `<main>` and footer. */
export function PageLayout({ children, maxWidth = "md" }: PageLayoutProps) {
  const { data: user } = useCurrentUser();
  const theme = useTheme();
  const [menuOpen, setMenuOpen] = useState(false);
  // Hidden with CSS rather than unmounted, so the same markup serves every
  // width; below `md` the drawer opens from the Menu button instead.
  const desktopOnly = { [theme.breakpoints.down("md")]: { display: "none" } };
  const mobileOnly = { [theme.breakpoints.up("md")]: { display: "none" } };

  return (
    <Box sx={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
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
      {/* Static, not sticky, so it never hides the focused element (2.4.11). */}
      <AppBar position="static" component="header" enableColorOnDark={false}>
        <Toolbar sx={{ gap: 2, flexWrap: "wrap", py: 1 }}>
          {user ? (
            <Button
              color="inherit"
              startIcon={<MenuIcon />}
              onClick={() => setMenuOpen(true)}
              aria-expanded={menuOpen}
              aria-controls="mobile-navigation"
              sx={{ minHeight: 44, ...mobileOnly }}
            >
              Menu
            </Button>
          ) : null}
          <Typography variant="h6" component="p" sx={{ fontWeight: 600, flexGrow: 1 }}>
            {APP_NAME}
          </Typography>
          <ColorModeToggle />
          {user ? <UserControls user={user} /> : null}
        </Toolbar>
      </AppBar>

      {user ? (
        <Drawer
          id="mobile-navigation"
          variant="temporary"
          open={menuOpen}
          onClose={() => setMenuOpen(false)}
          slotProps={{ paper: { sx: { width: DRAWER_WIDTH } } }}
          sx={mobileOnly}
        >
          <Stack direction="row" sx={{ justifyContent: "flex-end", p: 1 }}>
            <Button onClick={() => setMenuOpen(false)} sx={{ minHeight: 44 }}>
              Close menu
            </Button>
          </Stack>
          <Divider />
          <MainNavigation user={user} onNavigate={() => setMenuOpen(false)} />
        </Drawer>
      ) : null}

      <Box sx={{ display: "flex", flexGrow: 1 }}>
        {user ? (
          <Box
            sx={{
              width: DRAWER_WIDTH,
              flexShrink: 0,
              bgcolor: "background.paper",
              borderRight: 1,
              borderColor: "divider",
              ...desktopOnly,
            }}
          >
            <MainNavigation user={user} />
          </Box>
        ) : null}
        <Box sx={{ flexGrow: 1, minWidth: 0, display: "flex", flexDirection: "column" }}>
          <NavigationNotice />
          <Box
            component="main"
            id="main-content"
            tabIndex={-1}
            sx={{ py: 4, flexGrow: 1 }}
          >
            <Container maxWidth={maxWidth}>{children}</Container>
          </Box>
          {/* Full width with the link at the bottom left on every page,
              whatever the width of the page content above it. */}
          <Box
            component="footer"
            sx={{ py: 3, px: { xs: 2, sm: 3 }, borderTop: 1, borderColor: "divider" }}
          >
            <Link component={RouterLink} to="/accessibility">
              Accessibility statement
            </Link>
          </Box>
        </Box>
      </Box>
    </Box>
  );
}
