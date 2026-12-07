// Test helper: renders a component inside the same providers as the real app.
import { ThemeProvider } from "@mui/material/styles";
import { QueryClientProvider } from "@tanstack/react-query";
import { render, type RenderResult } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter } from "react-router";

import { clearCsrfToken } from "../src/api/client";
import { createQueryClient } from "../src/api/queryClient";
import { theme } from "../src/theme/theme";

/** Renders `ui` at `route` with a fresh query client and CSRF cache. */
export function renderWithProviders(ui: ReactElement, route = "/"): RenderResult {
  clearCsrfToken();
  return render(
    <ThemeProvider theme={theme}>
      <QueryClientProvider client={createQueryClient()}>
        <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}
