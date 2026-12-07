// Provides the light or dark theme and the switch between them.
import CssBaseline from "@mui/material/CssBaseline";
import { ThemeProvider } from "@mui/material/styles";
import useMediaQuery from "@mui/material/useMediaQuery";
import { useMemo, useState, type ReactNode } from "react";

import {
  ColorModeContext,
  readStoredChoice,
  storeChoice,
  type ColorModeChoice,
  type ColorModeValue,
} from "./colorMode";
import { buildTheme } from "./theme";

export function ColorModeProvider({ children }: { children: ReactNode }) {
  const prefersDark = useMediaQuery("(prefers-color-scheme: dark)", { noSsr: true });
  const [choice, setChoiceState] = useState<ColorModeChoice>(readStoredChoice);
  const mode = choice === "system" ? (prefersDark ? "dark" : "light") : choice;
  const theme = useMemo(() => buildTheme(mode), [mode]);

  const value = useMemo<ColorModeValue>(() => {
    const setChoice = (next: ColorModeChoice) => {
      storeChoice(next);
      setChoiceState(next);
    };
    return {
      mode,
      choice,
      setChoice,
      toggle: () => setChoice(mode === "dark" ? "light" : "dark"),
    };
  }, [mode, choice]);

  return (
    <ColorModeContext value={value}>
      <ThemeProvider theme={theme}>
        {/* enableColorScheme also makes native controls (date pickers,
            scrollbars) match the mode. */}
        <CssBaseline enableColorScheme />
        {children}
      </ThemeProvider>
    </ColorModeContext>
  );
}
