// Shows a message passed through navigation state (US10), for example
// "You have signed out." after redirecting to the sign-in page.
import Alert from "@mui/material/Alert";
import Snackbar from "@mui/material/Snackbar";
import { useState } from "react";
import { useLocation } from "react-router";

/** State a page can pass to `navigate(path, { state })` to show a notice. */
export interface NoticeState {
  notice?: string;
  /** Defaults to "success". Errors stay until dismissed. */
  severity?: "success" | "error";
}

/** Displays `location.state.notice` once, announced to screen readers. */
export function NavigationNotice() {
  const location = useLocation();
  const state = location.state as NoticeState | null;
  const notice = state?.notice;
  const severity = state?.severity ?? "success";
  const [dismissedKey, setDismissedKey] = useState<string | null>(null);
  const open = Boolean(notice) && dismissedKey !== location.key;
  const dismiss = () => setDismissedKey(location.key);

  return (
    <Snackbar
      open={open}
      autoHideDuration={severity === "success" ? 6000 : null}
      onClose={dismiss}
      anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
    >
      <Alert
        severity={severity}
        role={severity === "success" ? "status" : "alert"}
        variant="filled"
        onClose={dismiss}
      >
        {notice}
      </Alert>
    </Snackbar>
  );
}
