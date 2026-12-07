// Shows a confirmation passed through navigation state (US10), for example
// "You have signed out." after redirecting to the sign-in page.
import Alert from "@mui/material/Alert";
import Snackbar from "@mui/material/Snackbar";
import { useState } from "react";
import { useLocation } from "react-router";

/** State a page can pass to `navigate(path, { state })` to show a notice. */
export interface NoticeState {
  notice?: string;
}

/** Displays `location.state.notice` once, as an announced success message. */
export function NavigationNotice() {
  const location = useLocation();
  const notice = (location.state as NoticeState | null)?.notice;
  const [dismissedKey, setDismissedKey] = useState<string | null>(null);
  const open = Boolean(notice) && dismissedKey !== location.key;

  return (
    <Snackbar
      open={open}
      autoHideDuration={6000}
      onClose={() => setDismissedKey(location.key)}
      anchorOrigin={{ vertical: "top", horizontal: "center" }}
    >
      <Alert
        severity="success"
        role="status"
        variant="filled"
        onClose={() => setDismissedKey(location.key)}
      >
        {notice}
      </Alert>
    </Snackbar>
  );
}
