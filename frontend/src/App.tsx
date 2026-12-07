// Application shell: theme, server-state cache and routes.
import CssBaseline from "@mui/material/CssBaseline";
import { ThemeProvider } from "@mui/material/styles";
import { QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import { createQueryClient } from "./api/queryClient";
import { AppRoutes } from "./routes/AppRoutes";
import { theme } from "./theme/theme";

/** Root component: providers shared by every page. */
export function App() {
  // One client per App instance (kept in state so re-renders reuse it).
  const [queryClient] = useState(createQueryClient);
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <QueryClientProvider client={queryClient}>
        <AppRoutes />
      </QueryClientProvider>
    </ThemeProvider>
  );
}
