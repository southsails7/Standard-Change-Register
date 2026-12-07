// Custom MUI theme. Colours are chosen for WCAG 2.2 AA contrast; the full
// verification table is added in Phase 6 (accessibility pass).
import { createTheme } from "@mui/material/styles";

export const theme = createTheme({
  palette: {
    primary: {
      // #1565c0 on white is 5.75:1, and white text on it is 5.75:1 (AA ≥ 4.5).
      main: "#1565c0",
      contrastText: "#ffffff",
    },
    background: {
      default: "#f5f5f5",
    },
  },
  typography: {
    fontFamily: 'Roboto, "Helvetica Neue", Arial, sans-serif',
  },
});
