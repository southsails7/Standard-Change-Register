// Application shell: theme (light or dark), server-state cache, an error
// boundary (US10) and routes.
import { QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import { createQueryClient } from "./api/queryClient";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { AppRoutes } from "./routes/AppRoutes";
import { ColorModeProvider } from "./theme/ColorModeProvider";

/** Root component: providers shared by every page. */
export function App() {
  // One client per App instance (kept in state so re-renders reuse it).
  const [queryClient] = useState(createQueryClient);
  return (
    <ColorModeProvider>
      <QueryClientProvider client={queryClient}>
        <ErrorBoundary>
          <AppRoutes />
        </ErrorBoundary>
      </QueryClientProvider>
    </ColorModeProvider>
  );
}
