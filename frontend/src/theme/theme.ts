// Custom MUI themes, light and dark. Every colour pair used for text meets
// WCAG 2.2 AA (4.5:1) and every control boundary meets 3:1 (1.4.11); the
// pairs are verified in tests/theme.test.ts. See D10 and D41.
import { createTheme, type PaletteMode, type Theme } from "@mui/material/styles";

/** The colours each mode uses, kept in one place so tests can check them. */
export const PALETTES = {
  light: {
    primary: "#1565c0", // links, buttons, focus: 5.75:1 on white
    primaryText: "#ffffff",
    background: "#f5f5f5",
    paper: "#ffffff",
    text: "#212121",
    textSecondary: "#5e5e5e",
    error: "#c62828",
    success: "#1b5e20",
    warning: "#8a3a00",
    info: "#0d47a1",
    // Input borders: MUI's default rgba(0,0,0,0.23) is about 1.5:1, which
    // fails 1.4.11 Non-text Contrast, so a solid grey is used instead.
    controlBorder: "#767676",
    focus: "#1565c0",
    appBarFocus: "#ffffff", // focus ring on the blue app bar
    selectedBackground: "#e3f2fd",
    selectedText: "#0d47a1",
    avatar: "#0d47a1",
    avatarText: "#ffffff",
  },
  dark: {
    primary: "#90caf9",
    primaryText: "#000000",
    background: "#121212",
    paper: "#1e1e1e",
    text: "#f5f5f5",
    textSecondary: "#bdbdbd",
    error: "#ffb4ab",
    success: "#a5d6a7",
    warning: "#ffcc80",
    info: "#90caf9",
    controlBorder: "#8f8f8f",
    focus: "#90caf9",
    appBarFocus: "#90caf9",
    selectedBackground: "#173451",
    selectedText: "#bbdefb",
    avatar: "#90caf9",
    avatarText: "#000000",
  },
} as const;

/** Builds the theme for one colour mode. */
export function buildTheme(mode: PaletteMode): Theme {
  const colours = PALETTES[mode];
  return createTheme({
    palette: {
      mode,
      primary: { main: colours.primary, contrastText: colours.primaryText },
      error: { main: colours.error },
      success: { main: colours.success },
      warning: { main: colours.warning },
      info: { main: colours.info },
      background: { default: colours.background, paper: colours.paper },
      text: { primary: colours.text, secondary: colours.textSecondary },
    },
    typography: {
      fontFamily: 'Roboto, "Helvetica Neue", Arial, sans-serif',
    },
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          // A clear focus ring on everything (WCAG 2.4.7, 2.4.13).
          "*:focus-visible": {
            outline: `3px solid ${colours.focus}`,
            outlineOffset: "2px",
          },
          // <main> is only focused by the skip link; it needs no ring.
          "#main-content:focus-visible": { outline: "none" },
        },
      },
      MuiAppBar: {
        styleOverrides: {
          root: { "& *:focus-visible": { outlineColor: colours.appBarFocus } },
        },
      },
      MuiPaper: {
        // Dark mode would otherwise lighten raised surfaces with a gradient,
        // changing the background that text contrast was checked against.
        styleOverrides: { root: { backgroundImage: "none" } },
      },
      MuiOutlinedInput: {
        styleOverrides: {
          notchedOutline: { borderColor: colours.controlBorder },
        },
      },
    },
  });
}

/** The light theme (kept for code that does not need the mode switch). */
export const theme = buildTheme("light");
