// Application shell: theme (light or dark), server-state cache and routes.
import { QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import { createQueryClient } from "./api/queryClient";
import { AppRoutes } from "./routes/AppRoutes";
import { ColorModeProvider } from "./theme/ColorModeProvider";

/** Root component: providers shared by every page. */
export function App() {
  // One client per App instance (kept in state so re-renders reuse it).
  const [queryClient] = useState(createQueryClient);
  return (
    <ColorModeProvider>
      <QueryClientProvider client={queryClient}>
        <AppRoutes />
      </QueryClientProvider>
    </ColorModeProvider>
  );
}
